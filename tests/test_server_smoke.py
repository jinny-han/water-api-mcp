import water_api_mcp


def test_package_version_present() -> None:
    assert isinstance(water_api_mcp.__version__, str)
    assert water_api_mcp.__version__ != ""
