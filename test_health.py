def test_health_queries_the_temporary_database(client, db_path):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "database": "ok", "foreign_keys": True}
    # The query went to the temporary file, not /data.
    assert db_path.exists()
