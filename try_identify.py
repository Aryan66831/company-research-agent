from src.agent.identify import identify_company

for name in ["Infosys", "Apollo", "Zorblax Quantum Frogs Pvt Ltd"]:
    identity, usage = identify_company(name)
    print("=" * 60)
    print("Input:", name)
    print("Exists:", identity.exists)
    print("Chosen:", identity.chosen.name if identity.chosen else None)
    print("Alternatives:", [c.name for c in identity.alternatives])
    print("Reason:", identity.reason)
    print("Tokens:", usage)