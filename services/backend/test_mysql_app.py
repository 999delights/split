"""Domain authorization and balances using a disposable database."""
import unittest
from unittest.mock import patch
from sqlalchemy.exc import OperationalError
from sqlalchemy import text
from services.identity import testing
from .mysql_app import create_app

class DomainTest(unittest.TestCase):
 def setUp(self):
  # Split's migrations 001-006 on SQLite (services/identity/testing.py), the Split identity on them
  self.fixture=testing.IdentityFixture();self.fixture.setUp()
  self.identity=self.fixture.identity
  self.client=create_app(self.identity).test_client()
  session=self.fixture.verified();self.owner=session['user']['id']
  self.headers={'Authorization':'Bearer '+session['access_token']}
  other=self.identity.social('google','other',None,'test','127.0.0.1')
  self.other_headers={'Authorization':'Bearer '+other['access_token']}
 def test_health_checks_database(self):
  self.assertEqual(self.client.get('/health').status_code,200)
  with patch.object(self.identity.engine,'connect',side_effect=OperationalError('unavailable',{},Exception())):
   response=self.client.get('/health')
   self.assertEqual(response.status_code,503)
   self.assertEqual(response.json['status'],'unavailable')
 def tearDown(self):self.fixture.tearDown()
 def post(self,path,data,headers=None):return self.client.post('/api/v1/'+path,json=data,headers=headers or self.headers)
 def group(self):
  response=self.post('groups',{'name':'Trip'})
  self.assertEqual(response.status_code,200,response.json)
  return response.json['groups'][0]
 def test_anonymous_and_cross_user_access(self):
  self.assertEqual(self.client.get('/api/v1/state').status_code,401)
  group=self.group()
  state=self.client.get('/api/v1/state',headers=self.other_headers)
  self.assertEqual(state.json['groups'],[])
  self.assertEqual(self.post('groups/'+group['id']+'/members',{'name':'Intruder'},self.other_headers).status_code,404)
 def test_expense_and_settlement_preserve_balances(self):
  group=self.group();gid=group['id'];a=group['members'][0]['id']
  group=self.post('groups/'+gid+'/members',{'name':'Friend'}).json['groups'][0]
  b=next(m['id'] for m in group['members'] if m['id']!=a)
  payload={'name':'Dinner','amount':1000,'payer':a,'shares':{a:500,b:500}}
  r=self.post('groups/'+gid+'/expenses',payload)
  self.assertEqual(r.status_code,200,r.json)
  self.assertEqual(r.json['groups'][0]['balances'],{a:500,b:-500})
  self.assertEqual(self.post('groups/'+gid+'/settlements',{'sender':b,'receiver':a,'amount':501}).status_code,400)
  r=self.post('groups/'+gid+'/settlements',{'sender':b,'receiver':a,'amount':500})
  self.assertEqual(r.status_code,200,r.json)
  self.assertEqual(r.json['groups'][0]['balances'],{a:0,b:0})
 def test_invalid_share_total_rolls_back(self):
  group=self.group();a=group['members'][0]['id']
  r=self.post('groups/'+group['id']+'/expenses',{'name':'Invalid','amount':100,'payer':a,'shares':{a:99}})
  self.assertEqual(r.status_code,400)
  self.assertEqual(self.client.get('/api/v1/state',headers=self.headers).json['groups'][0]['expenses'],[])
 def test_profile_is_scoped_and_logout_blocks_domain(self):
  self.post('profile',{'nickname':'Owner'})
  state=self.client.get('/api/v1/state',headers=self.other_headers)
  self.assertNotEqual(state.json['profile']['nickname'],'Owner')
  self.identity.logout(self.owner,None,True)
  self.assertEqual(self.client.get('/api/v1/state',headers=self.headers).status_code,401)

 def test_member_binding_survives_changed_member_order_and_name(self):
  g=self.group();mid=g['my_member_id'];self.assertIsNotNone(mid)
  self.post('groups/'+g['id']+'/members',{'name':'Me'})
  with self.identity.engine.begin() as c:c.execute(text("UPDATE split_members SET name='Renamed owner' WHERE id=:m"),{'m':mid})
  g=self.client.get('/api/v1/state',headers=self.headers).json['groups'][0]
  self.assertEqual(g['my_member_id'],mid)
  self.assertEqual(g['members'][0]['id'],mid)

 def test_group_icon_edit_validates_and_preserves_expenses(self):
  g=self.group();gid=g['id'];mid=g['my_member_id']
  self.post('groups/'+gid+'/expenses',{'name':'Lunch','amount':100,'payer':mid,'shares':{mid:100}})
  r=self.post('groups/'+gid+'/settings',{'name':'Renamed','icon':20})
  self.assertEqual(r.status_code,200)
  self.assertEqual(r.json['groups'][0]['icon'],20)
  self.assertEqual(len(r.json['groups'][0]['expenses']),1)
  r=self.post('groups/'+gid+'/settings',{'name':'Must roll back','icon':21})
  self.assertEqual(r.status_code,400)
  self.assertEqual(self.client.get('/api/v1/state',headers=self.headers).json['groups'][0]['name'],'Renamed')

 def test_group_delete_is_owner_only_and_transactional(self):
  g=self.group();gid=g['id'];mid=g['my_member_id']
  self.post('groups/'+gid+'/expenses',{'name':'Lunch','amount':100,'payer':mid,'shares':{mid:100}})
  self.assertEqual(self.post('groups/'+gid+'/delete',{},self.other_headers).status_code,404)
  other=self.identity.authenticate(self.other_headers['Authorization'][7:])
  with self.identity.engine.begin() as c:
   c.execute(text("INSERT INTO split_group_users(group_id,user_id,role) VALUES(:g,:u,'editor')"),{'g':gid,'u':other['id']})
  self.assertEqual(self.post('groups/'+gid+'/delete',{},self.other_headers).status_code,404)
  self.assertEqual(self.post('groups/'+gid+'/delete',{}).status_code,200)
  with self.identity.engine.connect() as c:
   for table in ['split_groups','split_group_users','split_members','split_expenses','split_shares']:
    self.assertEqual(c.execute(text('SELECT COUNT(*) FROM '+table)).scalar(),0)

 def test_request_limits_auth_on_kit_terms_domain_small(self):
  big={'name':'x'*40000}
  self.assertEqual(self.client.post('/api/v1/groups',json=big,headers=self.headers).status_code,413)
  # the kit's routes take up to 1 MB: a 40 KB body reaches the route (and is refused for its content, not its size)
  self.assertEqual(self.client.post('/api/auth/login',json={'email':'user@example.com','password':'x'*40000}).status_code,401)
  self.assertEqual(self.client.post('/api/auth/login',data='x'*(1024*1024+1),content_type='application/json').status_code,413)
