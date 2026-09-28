
words = [
    "a",
    "aabc",
    "aabcabc",
    "ade",
    "adede",
    "aabcde",
    "aabcdede",
    "adeabc",
    "aab",
    "aabcd",
    "abc",
    "aabcdef"
]

for word in words:
    print(f"\nСлово: {word}")
    print(f"Автомат: {finite_automation(word)}")
    print(f"Регулярное выражение: {regg(word)}")

