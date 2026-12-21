-- Run ONCE as your admin/root user, after loading employer_database.sql.
-- The web app connects with this account, so even a bypassed filter cannot change data.
--
-- BEFORE RUNNING: replace both placeholders below.
--   <CLUSTER_PREFIX>   TiDB Cloud shows this in the Connect dialog (e.g. 'abc123'); on plain MySQL, drop the prefix and the dot.
--   <STRONG_PASSWORD>  a long random password. Never commit the real value to GitHub;
--                      it belongs only in Streamlit Cloud's Secrets (see .streamlit/secrets.toml.example).
-- TiDB Cloud alternative: create a user with the built-in role_readonly role under "SQL Users".
CREATE USER '<CLUSTER_PREFIX>.portfolio_ro'@'%' IDENTIFIED BY '<STRONG_PASSWORD>';
GRANT SELECT ON employer_database.* TO '<CLUSTER_PREFIX>.portfolio_ro'@'%';
