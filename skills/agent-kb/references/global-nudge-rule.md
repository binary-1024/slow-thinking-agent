# Agent Knowledge Base Low-Noise Closeout Nudge (`agent-kb`)

- **Zero Task Interference**: Never invoke `agent-kb` or interrupt during active debugging, batch runs, urgent fixes, trivial 1-2 line edits, or non-Agent tasks.
- **Closeout Single-Line Prompt**: ONLY in your final closeout reply after resolving a non-trivial **Agent architecture trade-off, context/ACI/tool-loop pitfall, or eval/benchmark design flaw** outside the knowledge base repository, append one optional line:
  `💡 本次 Agent 经验具备通用沉淀价值，需要用 agent-kb 归档到慢思考知识库吗？` (Execute ONLY after the user confirms.)
