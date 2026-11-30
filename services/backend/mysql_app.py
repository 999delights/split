"""Authenticated Split API over MySQL. Reuses the v0 expense calculation rules.

The accounts are app_kit's (vendor/app_kit): its /api/auth and Admin contract blueprints are mounted here, next to
the expense API at /api/v1 and the database-aware /health.
"""
import re
import os
from flask import Flask,request,jsonify
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from vendor.app_kit.identity.admin_api import blueprint as admin_blueprint
from vendor.app_kit.identity.errors import AuthError
from vendor.app_kit.identity.http_api import blueprint
from vendor.app_kit.web import MAX_BODY
from .server import snapshot,mutate

DOMAIN_BODY=32768  # the expense API keeps its small request limit; the kit's routes take up to MAX_BODY

TABLES=('groups','members','expenses','shares','settlements','group_legacy_metadata')
COLUMNS={'groups':'id,name,icon,currency','members':'id,group_id,name','expenses':'id,group_id,name,amount,payer,created',
         'shares':'expense_id,member_id,amount','settlements':'id,group_id,sender,receiver,amount,created'}

class Result:
 def __init__(self,rows):self.rows=rows
 def __iter__(self):return iter(self.rows)
 def fetchone(self):return self.rows[0] if self.rows else None

class ScopedConnection:
 def __init__(self,c,user):self.c,self.user=c,user
 def execute(self,sql,args=()):
  if 'sqlite_master' in sql:return Result([{'exists':1}])
  params={f'p{i}':v for i,v in enumerate(args)};parts=sql.split('?')
  sql=''.join(part+(f':p{i}' if i<len(parts)-1 else '') for i,part in enumerate(parts))
  if sql=='SELECT * FROM profile':
   return Result(list(self.c.execute(text('SELECT * FROM split_profiles WHERE id=:u'),{'u':self.user['id']}).mappings()))
  if sql.startswith('UPDATE profile SET'):
   sql=sql.replace('profile','split_profiles')+' WHERE id=:uid';params['uid']=self.user['id']
  created=sql.startswith('INSERT INTO groups ')
  member_created=sql.startswith('INSERT INTO members ')
  for table,columns in COLUMNS.items():sql=sql.replace('INSERT INTO '+table+' VALUES','INSERT INTO '+table+'('+columns+') VALUES')
  if sql.startswith('SELECT * FROM groups ORDER BY'):
   sql='SELECT g.* FROM split_groups g JOIN split_group_users u ON u.group_id=g.id WHERE u.user_id=:uid ORDER BY g.created_at DESC'
   params['uid']=self.user['id']
  else:
   for table in TABLES:sql=re.sub(r'\b'+table+r'\b','split_'+table,sql)
  result=self.c.execute(text(sql),params)
  if created:
   self.c.execute(text("INSERT INTO split_group_users(group_id,user_id,role) VALUES(:g,:u,'owner')"),{'g':args[0],'u':self.user['id']})
  if member_created:
   # The initial self member is inserted immediately after its new group.
   self.c.execute(text("UPDATE split_group_users SET member_id=:m WHERE group_id=:g AND user_id=:u AND role='owner' AND member_id IS NULL AND (SELECT COUNT(*) FROM split_members WHERE group_id=:g)=1"),{'m':args[0],'g':args[1],'u':self.user['id']})
  return Result(list(result.mappings()) if result.returns_rows else [])
 def executemany(self,sql,args):
  for values in args:self.execute(sql,values)


def create_app(identity):
 app=Flask(__name__);app.config['MAX_CONTENT_LENGTH']=MAX_BODY
 # Split mounts no notifications: no /api/notifications, no unsubscribe route
 app.register_blueprint(blueprint(identity),url_prefix='/api/auth')
 app.register_blueprint(admin_blueprint(identity),url_prefix=identity.product.admin_url_prefix())
 @app.errorhandler(413)
 def too_large(_):return jsonify(error='request_too_large'),413
 @app.errorhandler(AuthError)
 def auth_error(e):return jsonify(error=e.code),e.status
 @app.errorhandler(ValueError)
 def bad_request(e):return jsonify(error=str(e)),400
 @app.errorhandler(SQLAlchemyError)
 def database_error(_):return jsonify(error='Unable to save. Please retry.'),503
 @app.get('/health')
 def health():
  try:
   with identity.engine.connect() as c:c.execute(text('SELECT COUNT(*) FROM auth_sessions'))
  except SQLAlchemyError:return jsonify(status='unavailable',mode='mysql-identity'),503
  return {'status':'ok','mode':'mysql-identity','commit':os.environ.get('SPLIT_RELEASE_COMMIT')}
 @app.route('/api/v1/<path:path>',methods=['GET','POST'])
 def api(path):
  if request.content_length and request.content_length>DOMAIN_BODY:return jsonify(error='request_too_large'),413
  header=request.headers.get('Authorization','')
  user=identity.authenticate(header[7:] if header.startswith('Bearer ') else '')
  with identity.engine.begin() as c:
   # Serialize profile creation for this user; group mutations lock the shared group below.
   identity.lock_user(c,user['id'])
   if not identity.one(c,'SELECT id FROM split_profiles WHERE id=:u',u=user['id']):
    identity.execute(c,'INSERT INTO split_profiles(id,nickname) VALUES(:u,:n)',u=user['id'],n=user['display_name'])
   scoped=ScopedConnection(c,user)
   if request.method=='POST':
    data=request.get_json(silent=True)
    if not isinstance(data,dict):raise ValueError('Invalid request')
    if path.startswith('groups/'):
     group=path.split('/')[1]
     suffix=' FOR UPDATE' if c.dialect.name=='mysql' else ''
     permission=identity.one(c,"SELECT role FROM split_group_users WHERE group_id=:g AND user_id=:u"+suffix,g=group,u=user['id'])
     if not permission or permission['role'] not in ('owner','editor'):raise AuthError('group_not_found',404)
     identity.one(c,'SELECT id FROM split_groups WHERE id=:g'+suffix,g=group)
    if path.startswith('groups/') and path.endswith('/delete'):
     if len(path.split('/'))!=3 or permission['role']!='owner':raise AuthError('group_not_found',404)
     # Explicit deletion is owner-only. No import or migration deletes data.
     identity.execute(c,'DELETE FROM split_shares WHERE expense_id IN (SELECT id FROM split_expenses WHERE group_id=:g)',g=group)
     for table in ('split_expenses','split_settlements','split_group_users','split_members','split_group_legacy_metadata','split_groups'):
      column='id' if table=='split_groups' else 'group_id'
      identity.execute(c,f'DELETE FROM {table} WHERE {column}=:g',g=group)
    else:mutate(scoped,'/'+path,data)
   elif path!='state':raise AuthError('not_found',404)
   state=snapshot(scoped)
   for g in state['groups']:
    if hasattr(g.get('created_at'),'isoformat'):g['created_at']=g['created_at'].isoformat()
    row=identity.one(c,'SELECT member_id,role FROM split_group_users WHERE group_id=:g AND user_id=:u',g=g['id'],u=user['id'])
    mid=row['member_id'] if row else None
    g['role']=row['role'] if row else None
    g['my_member_id']=mid if any(m['id']==mid for m in g['members']) else None
    # Keep older mobile builds correct when a verified binding exists.
    if g['my_member_id']:g['members'].sort(key=lambda m:(m['id']!=mid,m['id']))
   return jsonify(state)
 return app
