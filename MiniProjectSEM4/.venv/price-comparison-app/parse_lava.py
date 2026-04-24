import re

def parse_html():
    with open("lava.html", "r", encoding="utf-8") as f:
        html = f.read()

    # Find the chunk of HTML containing "Buy now"
    match = re.search(r"(.{0,400}Buy now.{0,400})", html, re.IGNORECASE | re.DOTALL)
    if match:
        snippet = match.group(1)
        print("FOUND BUY NOW SNIPPET:")
        print(snippet)
    else:
        print("COULD NOT FIND 'Buy now'")

    match_emi = re.search(r"(.{0,400}Buy with EMI.{0,400})", html, re.IGNORECASE | re.DOTALL)
    if match_emi:
        print("\n\nFOUND BUY WITH EMI SNIPPET:")
        print(match_emi.group(1))

    match_cart = re.search(r"(.{0,400}Add to cart.{0,400})", html, re.IGNORECASE | re.DOTALL)
    if match_cart:
        print("\n\nFOUND ADD TO CART SNIPPET:")
        print(match_cart.group(1))

if __name__ == "__main__":
    parse_html()
