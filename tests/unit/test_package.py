import agent_from_scratch


def test_version_is_exposed():
    assert isinstance(agent_from_scratch.__version__, str)
