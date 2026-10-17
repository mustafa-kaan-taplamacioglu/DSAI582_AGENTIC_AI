"""The real `engines.toml`: the seven arm engines and the paraphrase model of spec §2.7 and D2."""

from pathlib import Path

import pytest
from support.llm import engine

from medivade.llm.engines import load_engines

ENGINES_FILE = Path(__file__).resolve().parents[2] / "engines.toml"


def test_the_seven_arm_engines_and_the_paraphrase_model_are_defined() -> None:
    engines = load_engines(ENGINES_FILE)
    arms = {name for name, e in engines.items() if e.role == "arm"}
    assert arms == {
        "haiku-5-5",
        "gpt-6-luna",
        "glm-5-3-flash",
        "deepseek-v4-1-flash-1017",
        "mimo-v2-6-flash",
        "qwen3-8-flash",
        "qwen3-5-4b-local",
    }
    assert {name for name, e in engines.items() if e.role == "paraphrase"} == {"gemma-4-31b"}


def test_ceilings_are_60k_in_the_cloud_and_12k_locally() -> None:
    engines = load_engines(ENGINES_FILE)
    assert engines["qwen3-5-4b-local"].request_ceiling == 12_384
    assert all(e.request_ceiling == 60_000 for n, e in engines.items() if n != "qwen3-5-4b-local")


def test_only_glm_thinks_and_only_ollama_is_free() -> None:
    engines = load_engines(ENGINES_FILE)
    assert {n for n, e in engines.items() if e.thinking == "low"} == {"glm-5-3-flash"}
    assert {n for n, e in engines.items() if e.price_out_per_mtok == 0} == {"qwen3-5-4b-local"}


def test_an_anthropic_engine_with_sampling_parameters_is_rejected() -> None:
    with pytest.raises(ValueError, match="sampling"):
        engine(
            adapter="anthropic",
            provider="anthropic",
            base_url=None,
            api_key_env="ANTHROPIC_API_KEY",
            openrouter_provider_order=(),
            temperature=0.7,
        )


def test_a_file_without_engine_tables_is_rejected(tmp_path: Path) -> None:
    empty = tmp_path / "engines.toml"
    empty.write_text("title = 'no engines'\n")
    with pytest.raises(ValueError, match="no \\[engines"):
        load_engines(empty)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"api_key_env": None}, "needs api_key_env"),
        (
            {
                "provider": "ollama",
                "openrouter_provider_order": (),
                "base_url": "http://localhost:11434/v1",
            },
            "no API key",
        ),
    ],
)
def test_credentials_match_the_provider(
    overrides: dict[str, str | tuple[str, ...] | None], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        engine(**overrides)
