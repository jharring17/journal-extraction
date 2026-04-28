import dagster as dg
import anthropic


class AnthropicResource(dg.ConfigurableResource):
    """Dagster resource wrapping the Anthropic client."""

    api_key: str
    model: str = "claude-sonnet-4-6"
    mock_mode: bool = False

    def get_client(self) -> anthropic.Anthropic:
        return anthropic.Anthropic(api_key=self.api_key)
