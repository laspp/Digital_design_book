"""Example 2, cycle 1: both masters want DMEM, D wins."""
from _xbar_matrix import matrix


def draw():
    return matrix('Example 2, cycle 1: both want the DMEM', {'D': 1, 'I': 1}, {'D': '00010', 'I': '00010'},
        {'IMEM': '00', 'DMEM': '11', 'UART': '00', 'Timer': '00', 'GPIO': '00'},
        {'IMEM': '00', 'DMEM': '01', 'UART': '00', 'Timer': '00', 'GPIO': '00'},
        {'IMEM': 0, 'DMEM': 1, 'UART': 0, 'Timer': 0, 'GPIO': 0})
