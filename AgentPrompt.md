Create the personal subagent to write pytest test cases for Spendly features in .claude/agents/
Invoke after implementing any feature to generate tests based on the feature spec, not the implementation.

Create a personal code-improver subagent in ~/.claude/agents/ that scans
files and suggests improvements for readability, performance, and best
practices. It should explain each issue, show the current code, and
provide an improved version. Make it read-only and have it use Sonnet.

claude mcp add add-json github'{
    "type": "http", 
    "url": "https://api.githubcopilot.com/mcp",
    "headers": {"Authorization": "Bearer <YOUR_GITHUB_PAT>"}
}'
