"""The LLM nodes' output schemas must be ones Gemini accepts.

Scripted models never send a schema anywhere, so without this check an
unsupported type (a tuple becomes prefixItems) only fails against Gemini.
"""

import pytest
from google.genai import _transformers, client

from field_shift.profile import FieldProfile, IntakeTurn


@pytest.mark.parametrize("schema", [FieldProfile, IntakeTurn])
def test_gemini_accepts_the_output_schema(schema) -> None:
    _transformers.t_schema(client.BaseApiClient(api_key="unused"), schema)
