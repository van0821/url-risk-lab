from app.database import engine


def test_database_connect_timeout_is_configured():
    _, connection_options = (
        engine.dialect.create_connect_args(engine.url)
    )

    assert int(connection_options.get("connect_timeout")) == 5

def test_database_uses_ipv4_loopback():
    assert engine.url.host == "127.0.0.1"