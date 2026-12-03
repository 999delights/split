"""Split on app_kit (vendor/app_kit): everything that makes the shared identity Split's own.

The accounts, sessions, account emails, Admin contract and account deletion are the kit's. What is Split's lives
here: the brand and wording of its emails, its six languages, its own Flask app (services/backend/mysql_app.py, which
mounts the kit's blueprints next to the expense API) and the rows an account deletion removes besides the kit's own.
Split has no notification tables and no push (uses_notifications=False).
"""
from vendor.app_kit.config import Brand, Hooks, ProductConfig

LANGUAGES = ('en', 'ro', 'fr', 'de', 'es', 'tr')   # the same six as the kit's

# Split's wording of six account emails (English; the other languages use the kit's own copy)
TEMPLATES = {
    'welcome': ('Less calculating. More time together.',
                'Hi {{display_name}},\n\n'
                'Welcome to Split Paper. Create a group for a trip, a shared home or a night out, '
                'add an expense and decide how to split it.\n\n'
                'See what you spent, what you owe and what you’re owed, all in one place.'),
    'email-verification': ('Confirm your email for Split Paper',
                           'Hi {{display_name}},\n\n'
                           'Confirm this address to enable email sign-in for your Split Paper '
                           'account. Your groups, shared expenses and balances stay together in '
                           'the same place.\n\n'
                           'A small step now, fewer things to keep track of later.'),
    'password-reset': ('A new password. The same shared expenses.',
                       'Hi {{display_name}},\n\n'
                       'You requested a password reset for Split Paper. Use the secure link below '
                       'to choose a new password.\n\n'
                       'Your groups, expenses and balances will not be changed.'),
    'password-changed': ('Your Split Paper password is now updated',
                         'Hi {{display_name}},\n\n'
                         'Your password has been changed. Existing app sign-in sessions have been '
                         'revoked, so sign in again on your devices.\n\n'
                         'Everything you have recorded in your groups stays in place.'),
    'identity-linked': ('{{provider}} is linked to your Split Paper account',
                        'Hi {{display_name}},\n\n'
                        'You can now use {{provider}} to sign in to your existing Split Paper '
                        'account. You will see the same groups, expenses and balances.\n\n'
                        'Another sign-in method, with nothing to split between accounts.'),
    'security-alert': ('Review access to your Split Paper account',
                       'Hi {{display_name}},\n\n'
                       'Open Split Paper to review your sign-in methods and active sessions after '
                       'an account security update.\n\n'
                       'Your groups and shared expenses remain linked to your account.'),
}

BRAND = Brand(
    name='Split Paper',
    sender_name='Split Paper',
    wordmark='Split Paper.',
    tagline='Split expenses with any group.',
    contact_email='split@dddcreate.com',
    layout='paper',
    background='#edf3ee',
    surface='#ffffff',
    ink='#24322a',
    muted='#5c6d62',
    line='#d8e3da',
    accent='#2bc653',
    button_ink='#092a12',
    radius=10,
    eyebrow='GOOD TIMES. CLEAR BALANCES.',
    footer='Spend together. Settle clearly.',
    templates=TEMPLATES,
)

# Group rows go with the account only when no other account is in the group (nobody else could reach them).
_ALONE = ('SELECT u.group_id FROM split_group_users u WHERE u.user_id=:u AND NOT EXISTS '
          '(SELECT 1 FROM split_group_users o WHERE o.group_id=u.group_id AND o.user_id<>:u)')


def delete_user_data(identity, c, uid):
    """Split's own rows of an account being purged, in the purge's transaction, before the kit deletes the identity
    rows. Every table with a foreign key to app_users that the kit does not know is here (split_profiles,
    split_group_users, split_imports), else the purge of that account fails. Groups the person shared with other
    accounts stay with them; groups nobody else is in go with every expense, share, settlement and member."""
    alone = [r['group_id'] for r in identity.execute(c, _ALONE, u=uid).mappings()]
    identity.execute(c, 'DELETE FROM split_group_users WHERE user_id=:u', u=uid)
    for group in alone:
        identity.execute(c, 'DELETE FROM split_shares WHERE expense_id IN '
                            '(SELECT id FROM split_expenses WHERE group_id=:g)', g=group)
        for table in ('split_expenses', 'split_settlements', 'split_group_users', 'split_members',
                      'split_group_legacy_metadata'):
            identity.execute(c, f'DELETE FROM {table} WHERE group_id=:g', g=group)
        identity.execute(c, 'DELETE FROM split_groups WHERE id=:g', g=group)
    identity.execute(c, 'DELETE FROM split_imports WHERE user_id=:u', u=uid)
    identity.execute(c, 'DELETE FROM split_profiles WHERE id=:u', u=uid)


def app_factory(identity, notifications):
    # Split's own app (auth, Admin contract, /api/v1, /health); Split mounts no notifications
    from services.backend.mysql_app import create_app
    return create_app(identity)


PRODUCT = ProductConfig(
    name='split',              # issuer split-auth-<env>, audience split-app-<env>, DB dev_split_db: as before
    brand=BRAND,
    google_dev_audience='single',   # DEV takes exactly one Google Web client id
    languages=LANGUAGES,
    uses_notifications=False,  # no notification tables: logout, revoke and the purge touch none
    hooks=Hooks(app_factory=app_factory, delete_user_data=delete_user_data),
)
