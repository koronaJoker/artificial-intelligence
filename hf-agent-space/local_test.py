"""Run one question locally, outside of the Space. Usage:

    set HF_TOKEN=hf_...
    python local_test.py "Which country won the 1994 FIFA World Cup?"
"""

import sys

from agent import GaiaAgent

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or (
        "What is the surname of the equerry who appears in the photograph "
        "with Queen Elizabeth II on the balcony of Buckingham Palace in 1999?"
    )
    print(GaiaAgent()(question))
