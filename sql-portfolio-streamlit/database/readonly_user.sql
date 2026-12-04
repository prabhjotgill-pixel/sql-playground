-- Run ONCE as your admin/root user, after loading employer_database.sql.
-- The web app connects with this account, so even a bypassed filter cannot change data.
-- TiDB Cloud: if it rejects the name, prefix it with the one shown in the Connect dialog
-- (e.g. 'abc123.portfolio_ro'), or create a user with the built-in role_readonly role under "SQL Users".
CREATE USER '2hGGnQLMFRmSUwg.portfolio_ro'@'%' IDENTIFIED BY '987851Ppgill';
GRANT SELECT ON employer_database.* TO '2hGGnQLMFRmSUwg.portfolio_ro'@'%';
