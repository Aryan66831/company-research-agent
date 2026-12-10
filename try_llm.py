from src.agent.llm import ask_llm, get_model

print("Model:", get_model())
out = ask_llm("In one sentence, what does Infosys do?")
print(out["text"])
print("Tokens in/out:", out["input_tokens"], out["output_tokens"])