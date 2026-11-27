import random


class Node:
    def __init__(self, value=None):
        self.value = value
        self.children = []


def create_tree(depth, width=2):
    if depth == 0:
        return Node(random.randint(-100,100))

    node = Node()

    for _ in range(width):
        node.children.append(create_tree(depth - 1, width))

    return node


iterations = 0
cuts = 0


def minimax(node, depth, alpha, beta, maximizing_player):
    global iterations, cuts

    if depth == 0:
        iterations += 1
        return node.value

    if maximizing_player:
        best_value = float("-inf")

        for child in node.children:
            value = minimax(
                child,
                depth - 1,
                alpha,
                beta,
                False
            )

            best_value = max(best_value, value)
            alpha = max(alpha, best_value)

            if beta <= alpha:
                cuts += 1
                break

        return best_value

    else:
        best_value = float("inf")

        for child in node.children:
            value = minimax(
                child,
                depth - 1,
                alpha,
                beta,
                True
            )

            best_value = min(best_value, value)
            beta = min(beta, best_value)

            if beta <= alpha:
                cuts += 1
                break

        return best_value


root = Node("MAX")

a = Node("MIN")
b = Node("MIN")

root.children = [a, b]

a.children = [
    Node(3),
    Node(5)
]

b.children = [
    Node(2),
    Node(9)
]

iterations = 0
cuts = 0

result = minimax(
    root,
    2,
    float("-inf"),
    float("inf"),
    True
)

print("Маленькое дерево:")
print("Результат:", result)
print("Итераций:", iterations)
print("Отсечений:", cuts)


DEPTH = 8
WIDTH = 2

tree = create_tree(DEPTH, WIDTH)

iterations = 0
cuts = 0

result = minimax(
    tree,
    DEPTH,
    float("-inf"),
    float("inf"),
    True
)

print()
print("Дерево по заданию:")
print("Глубина:", DEPTH)
print("Ширина:", WIDTH)
print("Результат:", result)
print("Итераций:", iterations)
print("Отсечений:", cuts)