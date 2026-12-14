from app.agents.router import route_message

CASES = [
    ("What's the difference between the Get Clássica and the Get Smart?", "knowledge"),
    ("What's the weather forecast in Porto Alegre tomorrow?", "web_search"),
    ("When will the money from yesterday's sales be deposited?", "support"),
    ("Do I need a bank account to receive my sales via Pix?", "knowledge"),
    ("My card machine won't connect to the internet, what should I do?", "support"),
    ("How does receivables advance (antecipação) work with Getnet?", "knowledge"),
    ("What's the euro exchange rate today?", "web_search"),
    ("My card machine is showing a transaction decline error.", "support"),
    ("How many installments can I split a sale into with the crediário?", "knowledge"),
]

ok = 0
for msg, expected in CASES:
    got = route_message(msg)["route"]
    ok += got == expected
    print("OK  " if got == expected else "ERRO", expected, "->", got, "|", msg)
print(f"\nAcertos: {ok}/{len(CASES)}")