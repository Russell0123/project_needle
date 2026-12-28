"""Independent DST bit decoder for test fixtures."""


def decode(path):
    data = path.read_bytes()
    assert data[-3:] == bytes.fromhex("0000f3")
    x = y = 0
    blocks = [[]]
    for j in range(512, len(data) - 3, 3):
        a, b, c = data[j : j + 3]
        if c == 195:
            blocks.append([])
            continue
        for byte, w in [(a, 1), (b, 3), (c & 60, 9)]:
            x += w * sum(n for i, n in enumerate([1, -1, 9, -9]) if byte & (1 << i))
            y += w * sum(n for i, n in enumerate([9, -9, 1, -1], 4) if byte & (1 << i))
        if c < 128:
            blocks[-1].append((x, y))
    return blocks
