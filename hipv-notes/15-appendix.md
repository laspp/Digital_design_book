# Address map and register maps

## Address map

| Index | Slave | Base | Size | Decoded bits |
|---|---|---|---|---|
| 0 (`SLAVE_IMEM`) | IMEM window | `0x0000_0000` | 64 KiB | `Addr[31:16]` |
| 1 (`SLAVE_DMEM`) | DMEM window | `0x1000_0000` | 64 KiB | `Addr[31:16]` |
| 2 (`SLAVE_UART`) | UART | `0x2000_0000` | 4 KiB | `Addr[31:12]` |
| 3 (`SLAVE_TIMER`) | Timer | `0x2000_1000` | 4 KiB | `Addr[31:12]` |
| 4 (`SLAVE_GPIO`) | GPIO | `0x2000_2000` | 4 KiB | `Addr[31:12]` |

Masters: `MASTER_D = 0` (data, higher priority), `MASTER_I = 1` (instruction).

## UART (`0x2000_0000`)

| Offset | Name | Access | Function |
|---|---|---|---|
| `0x00` | `CONF` | RW | reserved |
| `0x04` | `SPEED` | RW | clock cycles per bit, multiple of 16 |
| `0x08` | `TX` | RW | write: send byte 7:0 |
| `0x0C` | `RX` | RO | received byte, read pops the buffer |
| `0x10` | `STATUS` | RO | bit 1 RX available, bit 0 TX empty |

## Timer (`0x2000_1000`)

| Offset | Name | Access | Function |
|---|---|---|---|
| `0x00` | `CONF` | RW | bit 0 enable, bit 1 clear |
| `0x04` | `COUNT_LO` | RO | counter bits 31:0 |
| `0x08` | `COUNT_HI` | RO | counter bits 63:32 |
| `0x0C` | `CMP_LO` | RW | compare bits 31:0 |
| `0x10` | `CMP_HI` | RW | compare bits 63:32 |

## GPIO (`0x2000_2000`)

| Offset | Name | Access | Function |
|---|---|---|---|
| `0x00` | `GPO` | RW | output pins (LEDs) |
| `0x04` | `GPI` | RO | input pins (switches), registered |
