"""Statistical token and price estimates for the approval screen.

About four characters count as one token, the usual public estimate.
The rates are a small-model published price so an administrator can see
what usage would cost. Nothing here charges a card.
"""

INPUT_USD_PER_MILLION = 0.15
OUTPUT_USD_PER_MILLION = 0.60


def count_tokens(text: str) -> int:
    compact = (text or "").strip()
    if not compact:
        return 0
    return max(1, (len(compact) + 3) // 4)


def price_usd(input_tokens: int, output_tokens: int) -> float:
    return (
        int(input_tokens or 0) * INPUT_USD_PER_MILLION
        + int(output_tokens or 0) * OUTPUT_USD_PER_MILLION
    ) / 1_000_000


def fee_cents(input_tokens: int, output_tokens: int) -> int:
    return int(round(price_usd(input_tokens, output_tokens) * 100))


def price_label(input_tokens: int, output_tokens: int) -> str:
    usd = price_usd(input_tokens, output_tokens)
    if usd <= 0:
        return "$0.00"
    if usd < 0.01:
        return f"${usd:.6f}"
    return f"${usd:.2f}"


def meter(request_text: str, saved_text: str) -> tuple[int, int, int]:
    incoming = count_tokens(request_text)
    outgoing = count_tokens(saved_text)
    return incoming, outgoing, fee_cents(incoming, outgoing)


def pricing_public() -> dict:
    return {
        "input_usd_per_million": INPUT_USD_PER_MILLION,
        "output_usd_per_million": OUTPUT_USD_PER_MILLION,
        "note": (
            "Estimated from the text each run reads and the pages it saves. "
            "About four characters count as one token. "
            f"Input ${INPUT_USD_PER_MILLION:.2f} per million tokens, "
            f"output ${OUTPUT_USD_PER_MILLION:.2f} per million. "
            "This is a statistical price, not a charge."
        ),
    }
