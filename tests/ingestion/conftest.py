
import os
from unittest.mock import MagicMock

import pytest

os.environ.setdefault("SNOWFLAKE_ACCOUNT", "testaccount.us-east-1")
os.environ.setdefault("SNOWFLAKE_USER", "test_user")
os.environ.setdefault("SNOWFLAKE_PASSWORD", "test_password")
os.environ.setdefault("CENSUS_API_KEY", "test_census_key")
os.environ.setdefault("FRED_API_KEY", "test_fred_key")


@pytest.fixture
def mock_snowflake_cursor():
   
    return MagicMock()