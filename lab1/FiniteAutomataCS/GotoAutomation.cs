public class GotoAutomation
{
    public static bool Check(string word)
    {
        int i = 0;

        goto q0;

    dead:
        return false;

    q0:
        if (i >= word.Length)
            goto dead;

        if (word[i++] == 'a')
            goto q1;

        goto dead;

    q1:
        if (i >= word.Length)
            return word != "a";

        char symbol = word[i++];

        if (symbol == 'a')
            goto q2;

        if (symbol == 'd')
            goto q4;

        goto dead;

    q2:
        if (i >= word.Length)
            goto dead;

        if (word[i++] == 'b')
            goto q3;

        goto dead;

    q3:
        if (i >= word.Length)
            goto dead;

        if (word[i++] == 'c')
            goto q1;

        goto dead;

    q4:
        if (i >= word.Length)
            goto dead;

        if (word[i++] == 'e')
            goto q5;

        goto dead;

    q5:
        if (i >= word.Length)
            return true;

        if (word[i++] == 'd')
            goto q4;

        goto dead;
    }
}