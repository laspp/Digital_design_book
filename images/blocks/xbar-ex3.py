"""Example 3: unmapped address."""
from _xbar_matrix import matrix


def draw():
    return matrix('Example 3: unmapped address', {'D': 1, 'I': 0}, {'D': '00000', 'I': '00000'},
        {'IMEM': '00', 'DMEM': '00', 'UART': '00', 'Timer': '00', 'GPIO': '00'},
        {'IMEM': '00', 'DMEM': '00', 'UART': '00', 'Timer': '00', 'GPIO': '00'},
        {'IMEM': 0, 'DMEM': 0, 'UART': 0, 'Timer': 0, 'GPIO': 0},
        decerr={'D': 1})
