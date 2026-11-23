CREATE USER agent_hub_app WITH PASSWORD 'replace-at-deploy' NOSUPERUSER NOBYPASSRLS;
GRANT CONNECT ON DATABASE agent_hub TO agent_hub_app;
