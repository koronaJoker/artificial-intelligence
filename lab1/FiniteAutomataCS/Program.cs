class Program
{
    static void Main()
    {
        string[] words =
        {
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
        };

        foreach (string word in words)
        {
            bool result = GotoAutomation.Check(word);

            Console.WriteLine(
                $"Слово: {word} -> {result}"
            );
        }
    }
}