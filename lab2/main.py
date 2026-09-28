class Node:
    def __init__(self, value = None):
        self.value = value
        self.children = []


def print_tree(node, level=0):
    print(" " * level + str(node.value))  

    for child in node.children:
        print_tree(child, level+1) 

# def find_min(node):
#     min_value = node.value
#     for child in node.children:
#         min_value = min(min_value, find_min(child))
        
#     return min_value

# def find_max(node):
#     max_value = node.value
#     for child in node.children:
#         max_value = max(max_value, find_max(child))
        
#     return max_value

def minimax(node, is_max=True):
    if (len(node.children) == 0):
        return node.value

    values = []

    for child in node.children:
        values.append(minimax(child, not is_max))

    if (is_max):
        return max(values)
    else:
        return min(values)
    
root = Node(1)

a = Node(2)
b = Node(3)
c = Node(4)
d = Node (9)
e = Node(0)
root.children.append(a)
root.children.append(c)
a.children.append(b)
c.children.append(d)
root.children.append(e)

print_tree(root)
print(minimax(root))
