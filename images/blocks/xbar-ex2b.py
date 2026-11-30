"""Example 2, cycle 2: the DMEM is busy, I is granted but not connected."""
from _xbar_matrix import matrix


def draw():
    return matrix('Example 2, cycle 2: the DMEM is busy', {'D': 0, 'I': 1}, {'D': '00010', 'I': '00010'},
        {'IMEM': '00', 'DMEM': '10', 'UART': '00', 'Timer': '00', 'GPIO': '00'},
        {'IMEM': '00', 'DMEM': '10', 'UART': '00', 'Timer': '00', 'GPIO': '00'},
        {'IMEM': 0, 'DMEM': 0, 'UART': 0, 'Timer': 0, 'GPIO': 0},
        note='the arbiter grants I, but SlaveBusy keeps SReq at 0')
