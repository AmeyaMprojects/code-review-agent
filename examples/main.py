import base64
import re
import json
import sys
import struct

def bitmap_extraction(b64_data: str) -> int:
    try:
        bmp_data = base64.b64decode(b64_data)
    except Exception:
        return 0

    pixel_data = bmp_data[54:]

    ascii_str = ''.join(chr(b) for b in pixel_data if 32 <= b <= 126)
    match = re.search(r'ABC\{(\d+)\}', ascii_str)
    if match:
        return int(match.group(1))

    for offset in range(3):
        channel_bytes = pixel_data[offset::3]
        ascii_str = ''.join(chr(b) for b in channel_bytes if 32 <= b <= 126)
        match = re.search(r'ABC\{(\d+)\}', ascii_str)
        if match:
            return int(match.group(1))

    bits = []
    for b in pixel_data:
        bits.append(str(b & 1))
    chars = []
    for i in range(0, len(bits) - 7, 8):
        byte = int(''.join(bits[i:i+8]), 2)
        if 32 <= byte <= 126:
            chars.append(chr(byte))
        else:
            chars.append('.')
    ascii_str = ''.join(chars)
    match = re.search(r'ABC\{(\d+)\}', ascii_str)
    if match:
        return int(match.group(1))

    return 0

def pcap_pattern_search(pcap_bytes: bytes) -> int:
    if len(pcap_bytes) < 24:
        return 0
    magic = pcap_bytes[:4]
    if magic not in [b'\xd4\xc3\xb2\xa1', b'\xa1\xb2\xc3\xd4', b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d']:
        ascii_str = ''.join(chr(b) if 32 <= b <= 126 else '.' for b in pcap_bytes)
        match = re.search(r'ABC\{(\d+)\}', ascii_str)
        if match:
            number = int(match.group(1))
            return (number % 10007) + 3
        return 0

    idx = 24
    while idx + 16 <= len(pcap_bytes):
        incl_len = struct.unpack('<I', pcap_bytes[idx+8:idx+12])[0]
        pkt_start = idx + 16
        pkt_end = pkt_start + incl_len
        if pkt_end > len(pcap_bytes):
            break
        pkt_data = pcap_bytes[pkt_start:pkt_end]
        ascii_str = ''.join(chr(b) if 32 <= b <= 126 else '.' for b in pkt_data)
        match = re.search(r'ABC\{(\d+)\}', ascii_str)
        if match:
            number = int(match.group(1))
            return (number % 10007) + 3
        idx = pkt_end
    return 0

def mysticlang_sim(mem_bytes: bytes, mem_addr: int) -> int:
    regs = [0] * 16
    memory = [0] * 256
    Z = 0
    ip = 0
    stack = []
    program = list(mem_bytes)
    prog_len = len(program)
    while ip < prog_len:
        opcode = program[ip]
        if opcode == 0x01:  # set imm8, %rX
            if ip + 2 >= prog_len:
                break
            imm8 = program[ip+1]
            reg = program[ip+2]
            if reg > 15:
                break
            regs[reg] = imm8 & 0xFF
            ip += 3
        elif opcode == 0x02:  # sum %rX, %rY
            if ip + 2 >= prog_len:
                break
            rx = program[ip+1]
            ry = program[ip+2]
            if rx > 15 or ry > 15:
                break
            regs[ry] = (regs[ry] + regs[rx]) & 0xFF
            ip += 3
        elif opcode == 0x03:  # sub %rX, %rY
            if ip + 2 >= prog_len:
                break
            rx = program[ip+1]
            ry = program[ip+2]
            if rx > 15 or ry > 15:
                break
            result = (regs[ry] - regs[rx]) & 0xFF
            regs[ry] = result
            Z = int(result == 0)
            ip += 3
        elif opcode == 0x04:  # goto addr8
            if ip + 1 >= prog_len:
                break
            addr8 = program[ip+1]
            ip = addr8
        elif opcode == 0x05:  # ifzero addr8
            if ip + 1 >= prog_len:
                break
            addr8 = program[ip+1]
            if Z:
                ip = addr8
            else:
                ip += 2
        elif opcode == 0x06:  # load addr8, %rX
            if ip + 2 >= prog_len:
                break
            addr8 = program[ip+1]
            reg = program[ip+2]
            if reg > 15 or addr8 > 255:
                break
            regs[reg] = memory[addr8]
            ip += 3
        elif opcode == 0x07:  # store %rX, addr8
            if ip + 2 >= prog_len:
                break
            reg = program[ip+1]
            addr8 = program[ip+2]
            if reg > 15 or addr8 > 255:
                break
            memory[addr8] = regs[reg]
            ip += 3
        elif opcode == 0x08:  # call addr8
            if ip + 1 >= prog_len:
                break
            addr8 = program[ip+1]
            regs[15] = (regs[15] - 1) & 0xFF
            memory[regs[15]] = (ip + 2) & 0xFF
            ip = addr8
        elif opcode == 0x09:  # ret
            ret_addr = memory[regs[15]]
            regs[15] = (regs[15] + 1) & 0xFF
            ip = ret_addr
        elif opcode == 0xFF:  # halt
            break
        else:
            break
    if 0 <= mem_addr <= 255:
        return memory[mem_addr]
    return 0

def main():
    COMMON_BMP_B64 = (
        "Qk02AwAAAAAAADYAAAAoAAAAEAAAABAAAAABABgAAAAAAAADAAATCwAAEwsAAAAAAAAAAAAAzOvv+fL9+Mz02vLa1s/Z2OH8ysz109Hw8u/R1+nS+uva8Obhzufd2tzW09DT5PPiyObN+fzK9Oj14tbpztvJ7OP/9+DZ8dHM7trn+dPx29zU49fY2fnOztT02ejx2/ji2ur1/tDoy8jz3/bS6PzQ+OzSyuHY//Xr/sr30NLf/erM49re+NTv8PHs0u/k6dDy4Nfb2tXL4+XZ49PN4tjh3/br4uHQ6ujn1tzp/vHu//Tt+cjz9eXL0O3X/PDS8Pn2/PDZ6uHr4+vl9/3Vyu3l6/bS+eTly93o6u3W3tjJ68j1/97m3fr9+vPIzNzk08rq/Org+/fw1+T0+d/z1e/e39fV+u/K1+jbzPzlzM7w6tz38NPiyPf2+vn90Nbx3OPn2NLN8OTi9PHl2ubL6P/51tDk9tDz3O/n79D0///W88741fji1/jR7+3t1dnuyNPr7OHj7M3x0+ro4P3w5eL45+vu5d/s9OHW0dPU0N3e4ufQ3uTR7tvk5s3h//D3z/fO+uPd7vbl/v3m7eHj0uT34OnY+Nbs9eH609XX79bLyunNy8zM0N3qy83O5PrS5Pjl4vvS39v//ePM6vTv6e7Jy8/u5cnW9/Dt/8jj4PDj9/Dt0uj52ebR8P/9z8nc/fLb5f/h2OLI6+br6t3U8O3T9srU1Pf07dbS1Of30/7i2Nz93uvY1fLs6Ov03c3f0OLM7ePQ2eDd/Pz55uDK+8nczt3l2/Xj/8nl88rxytT/zfjN09bK0N3P0svt7PDo2fXv3tf04+ba4uzjz93Q39/268vO1NTV+Ov24OjQ+Prv+N3P0eHl3O35z97Z0ePk687i6ebl0dvm2vrs0NHs9+DI6M/079zW7O3Y4f789ezV4ej77fPi5/XU5sjk2d7k2ena8sjl5Oj599zv3ufZ5tblytTY0d/b5+vd583zztLr3vfr+u/j2PrZ0vf3yOTy4NLx8ej/69zS5N7w8srV9//k6Or54NLs++ff38/R383i79Dn+OTy2ubS0e7S39n159Xs"
    )

    try:
        input_b64 = input().strip()
        input_json = base64.b64decode(input_b64)
        data = json.loads(input_json)
    except Exception:
        print("0 0 0")
        return

    n = data.get("n", 0)
    cases = data.get("data", [])
    bmp_ans = bitmap_extraction(COMMON_BMP_B64)

    for idx, case in enumerate(cases):
        try:
            pcap_bytes = base64.b64decode(case.get("pcap", ""))
        except Exception:
            print(f"{bmp_ans} 0 0")
            continue
        pcap_ans = pcap_pattern_search(pcap_bytes)

        try:
            myst_bytes = base64.b64decode(case.get("myst", ""))
        except Exception:
            print(f"{bmp_ans} {pcap_ans} 0")
            continue
        mem_addr = case.get("memory_address", 0)
        myst_ans = mysticlang_sim(myst_bytes, mem_addr)

        print(f"{bmp_ans} {pcap_ans} {myst_ans}")

if __name__ == "__main__":
    main()