# TODO - Run project with MySQL credentials

- [ ] Patch `load_nav_json.py` to use MySQL host=localhost port=3304 user=root password=root
- [ ] Patch (if needed) any other script that uses MySQL credentials
- [ ] Run `sql/schema.sql` against MySQL to ensure `mf_analytics` DB + tables exist
- [ ] Ensure `data/raw/` contains required JSON files (or run `live_nav_fetch.py` locally if internet allowed)
- [ ] Run ingestion: `python load_nav_json.py <one or more json files from data/raw/>`
- [ ] Run verification: `mysql -u root -P 3304 mf_analytics < sql/verify.sql`
- [ ] If a dashboard entrypoint exists, run it (otherwise stop after DB is ready)
