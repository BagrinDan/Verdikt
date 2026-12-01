

def reasoning_prompt():
    return "You are an advanced vulnerability detection model.\n" \
            "A static analyzer (CodeQL) reported a possible vulnerability. Below is the data-flow path from the untrusted source " \
            "to the sink.\nAnalyze it step-by-step to determine whether untrusted data really reaches the sink without being " \
            "neutralized (escaped, validated, parameterized, or replaced by a constant).\n\n{alert}\n\n" \
            "Reason briefly (at most 8 sentences), then give the final answer: is this a real vulnerability, or a false positive?"


def force_answer():
    return "Stop reasoning. Reply with exactly one word: YES if this is a real vulnerability (untrusted data reaches the sink " \
            "unneutralized), NO if it is a false positive."
