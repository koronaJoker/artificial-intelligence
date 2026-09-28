# Лабораторная работа №1
## Тема: Реализация конечного автомата для распознавания формальных языков

### Вариант 7

`a(abc)ⁿ(de)ᵐ`, n ≥ 0, m ≥ 0, n + m ≥ 1

Описание конечного автомата

Для лабораторной работы задан язык:

$$ L=\{a(abc)^n(de)^m \mid n\geq0,\ m\geq0,\ n+m\geq1\} $$


## Цель работы: 
Изучить теорию конечных автоматов, научиться их изображать графически и реализовывать программно решения.

## Задание 1: графическое представление

![alt text](images/image.png)

Это означает:

- слово обязательно начинается с a;
- затем должно встретиться хотя бы одно повторение блока abc или de;
- блок (abc) может повторяться любое количество раз;
- блок (de) может повторяться любое количество раз;
- после начала блока de возвращаться к abc уже нельзя.

### Допустимые слова:
    aabc          n=1, m=0
    aabcabc       n=2, m=0
    ade           n=0, m=1
    adede         n=0, m=2
    aabcde        n=1, m=1
    aabcabcde     n=2, m=1

| Состояние | `a`   | `b`   | `c`   | `d`   | `e`   | Доступность |
| --------- | ----- | ----- | ----- | ----- | ----- | ----------- |
| **→ q0**  | q1    | qdead | qdead | qdead | qdead | начальное   |
| **q1**    | qdead | q2    | qdead | q4    | qdead | —           |
| **q2**    | qdead | qdead | q3    | qdead | qdead | —           |
| **← q3**  | q1    | qdead | qdead | q4    | qdead | конечное    |
| **q4**    | qdead | qdead | qdead | qdead | q5    | —           |
| **← q5**  | qdead | qdead | qdead | q4    | qdead | конечное    |
| **qdead** | qdead | qdead | qdead | qdead | qdead | тупиковое   |


## Задание 2: Программная реализация функции

### Готовый код на Python:

```py
def finite_automation(word):
    state = "q0"

    for symbol in word:

        if state == "q0":
            if symbol == "a":
                state = "q1"
            else:
                state = "dead"

        elif state == "q1":
            if symbol == "a":
                state = "q2"
            elif symbol == "d":
                state = "q4"
            else:
                state = "dead"

        elif state == "q2":
            if symbol == "b":
                state = "q3"
            else:
                state = "dead"

        elif state == "q3":
            if symbol == "c":
                state = "q1"
            else:
                state = "dead"

        elif state == "q4":
            if symbol == "e":
                state = "q5"
            else:
                state = "dead"

        elif state == "q5":
            if symbol == "d":
                state = "q4"
            else:
                state = "dead"

        elif state == "dead":
            state = "dead"


    if state == "q1":
        if word == "a":
            return False

        return True

    elif state == "q5":

        return True

    else:
        return False

```

**где:**

**`Функция finite_automation(word)`**:
- реализует конечный автомат, проверяющий принадлежность слова заданному языку.

**`Основные моменты:`**

1. `state` хранит текущее состояние автомата.
2. `for symbol in word` — слово обрабатывается посимвольно.
3. `if/elif` задают переходы между состояниями.
4. `dead` — тупиковое состояние для неправильных символов.
5. `q5 и корректно завершённый q1` — принимающие состояния.
6. `True` — слово подходит, `False` — не подходит.

## Реализация через регулярное выражение:

```py
def regg(word):
    pattern = r"^a(?:(abc)+(de)*|(de)+)$"

    return re.fullmatch(pattern, word) is not None

```

## Реализация через оператор перехода goto:

```cs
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
            return false;
        
        if (word[i++] == 'a') 
            goto q1;
        
        goto dead;

    q1:
        if (i >= word.Length) 
            return word != "a"; 
        
        char symbol = word[i++];
        if (symbol == 'a') 
            goto q2;
        else if (symbol == 'd') 
            goto q4;
        else 
            goto dead;

    q2:
        if (i >= word.Length) 
            return false;
        
        if (word[i++] == 'b') 
            goto q3;
        
        goto dead;

    q3:
        if (i >= word.Length) 
            return false;
        
        if (word[i++] == 'c') 
            goto q1;
        
        goto dead;

    q4:
        if (i >= word.Length) 
            return false;
        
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
```


## Тестирование программы:

```py

#Тестируемые слова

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
```

```py
for word in words:
    print(f"\nСлово: {word}")
    print(f"Автомат: {finite_automation(word)}")
    print(f"Регулярное выражение: {regg(word)}")

```

![alt text](images/image-1.png)

![alt text](images/image-3.png)

# Вывод

В ходе лабораторной работы был изучен принцип построения конечного автомата для распознавания формального языка. Для заданного языка `a(abc)^n(de)^m`, где `n ≥ 0`, `m ≥ 0`, `n + m ≥ 1`, была составлена схема переходов, определены начальное, конечные и тупиковое состояния.

Также была выполнена программная реализация автомата на Python и C# с использованием оператора перехода `goto`. Дополнительно была реализована проверка слов с помощью регулярного выражения. В результате тестирования было подтверждено, что автомат корректно принимает строки, принадлежащие заданному языку, и отклоняет строки, нарушающие порядок символов или структуру блоков `abc` и `de`.

Таким образом, цель лабораторной работы достигнута: были закреплены навыки описания формального языка, построения конечного автомата и его программной реализации.
