from app.usage.token_tracker import calculate_cost

cost = calculate_cost(
    model="gpt-5.4-nano",
    input_tokens=100000,
    output_tokens=20000,
)

print("Estimated cost:", cost)