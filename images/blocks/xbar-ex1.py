"""Example 1: no contention. D stores to GPIO, I fetches from IMEM."""
from _xbar_matrix import matrix


def draw():
    return matrix('Example 1: different slaves', {'D': 1, 'I': 1}, {'D': '10000', 'I': '00001'},
        {'IMEM': '10', 'DMEM': '00', 'UART': '00', 'Timer': '00', 'GPIO': '01'},
        {'IMEM': '10', 'DMEM': '00', 'UART': '00', 'Timer': '00', 'GPIO': '01'},
        {'IMEM': 1, 'DMEM': 0, 'UART': 0, 'Timer': 0, 'GPIO': 1})
