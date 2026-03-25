"""
Практическая работа 1. Реализация шифра "Кузнечик" (ГОСТ Р 34.12-2015)
Язык: Python 3
"""

import sys
import os

# Таблица замен (S-блок) из стандарта
pi = [
    252, 238, 221,  17, 207, 110,  49,  22, 251, 196, 250, 218,  35, 197,   4,  77,
    233, 119, 240, 219, 147,  46, 153, 186,  23,  54, 241, 187,  20, 205,  95, 193,
    249,  24, 101,  90, 226,  92, 239,  33, 129,  28,  60,  66, 139,   1, 142,  79,
      5, 132,   2, 174, 227, 106, 143, 160,   6,  11, 237, 152, 127, 212, 211,  31,
    235,  52,  44,  81, 234, 200,  72, 171, 242,  42, 104, 162, 253,  58, 206, 204,
    181, 112,  14,  86,   8,  12, 118,  18, 191, 114,  19,  71, 156, 183,  93, 135,
     21, 161, 150,  41,  16, 123, 154, 199, 243, 145, 120, 111, 157, 158, 178, 177,
     50, 117,  25,  61, 255,  53, 138, 126, 109,  84, 198, 128, 195, 189,  13,  87,
    223, 245,  36, 169,  62, 168,  67, 201, 215, 121, 214, 246, 124,  34, 185,   3,
    224,  15, 236, 222, 122, 148, 176, 188, 220, 232,  40,  80,  78,  51,  10,  74,
    167, 151,  96, 115,  30,   0,  98,  68,  26, 184,  56, 130, 100, 159,  38,  65,
    173,  69,  70, 146,  39,  94,  85,  47, 140, 163, 165, 125, 105, 213, 149,  59,
      7,  88, 179,  64, 134, 172,  29, 247,  48,  55, 107, 228, 136, 217, 231, 137,
    225,  27, 131,  73,  76,  63, 248, 254, 141,  83, 170, 144, 202, 216, 133,  97,
     32, 113, 103, 164,  45,  43,   9,  91, 203, 155,  37, 208, 190, 229, 108,  82,
     89, 166, 116, 210, 230, 244, 180, 192, 209, 102, 175, 194,  57,  75,  99, 182,
]

# Обратная таблица замен
pi_inv = [0] * 256
for _i in range(256):
    pi_inv[pi[_i]] = _i

# Коэффициенты для линейного преобразования l
# взяты из стандарта ГОСТ Р 34.12-2015
l_coeff = [148, 32, 133, 16, 194, 192, 1, 251, 1, 192, 194, 16, 133, 32, 148, 1]


def multiply_gf(a, b):
    """Умножение в поле Галуа GF(2^8)
    Неприводимый многочлен: p(x) = x^8 + x^7 + x^6 + x + 1 (0x1C3)
    """
    result = 0
    for i in range(8):
        if b & 1:
            result ^= a
        hi_bit = a & 0x80
        a = (a << 1) & 0xFF
        if hi_bit:
            # редуцирование по модулю p(x): x^8 -> x^7 + x^6 + x + 1 = 0xC3
            a ^= 0xC3
        b >>= 1
    return result


def apply_S(block):
    """Нелинейная замена S, применяем таблицу pi к каждому байту"""
    return [pi[b] for b in block]


def apply_S_inv(block):
    """Обратная замена S^(-1)"""
    return [pi_inv[b] for b in block]


def apply_X(key, block):
    """Сложение с ключом (XOR)"""
    return [key[i] ^ block[i] for i in range(16)]


def apply_R(block):
    """Преобразование R это один шаг линейного преобразования
    Вычисляет l(a15...a0) и сдвигает блок
    """
    # считаем свертку в поле Галуа
    new_byte = 0
    for i in range(16):
        new_byte ^= multiply_gf(block[i], l_coeff[i])
    # сдвигаем: новый байт в начало, остальные сдвигаются
    return [new_byte] + block[:15]


def apply_R_inv(block):
    """Обратное преобразование R^(-1)"""
    # последний элемент вычисляется через l
    temp = block[1:] + [block[0]]
    new_byte = 0
    for i in range(16):
        new_byte ^= multiply_gf(temp[i], l_coeff[i])
    temp[15] = new_byte
    return temp


def apply_L(block):
    """Линейное преобразование L = R^16"""
    result = block[:]
    for i in range(16):
        result = apply_R(result)
    return result


def apply_L_inv(block):
    """Обратное линейное преобразование L^(-1) = (R^(-1))^16"""
    result = block[:]
    for i in range(16):
        result = apply_R_inv(result)
    return result


def make_round_keys(master_key):
    """Развертка мастер-ключа (256 бит) в 10 раундовых ключей
    Первые два это половинки мастер-ключа, остальные через сеть Фейстеля
    """
    # разделяем ключ на две половины
    k1 = list(master_key[:16])
    k2 = list(master_key[16:32])
    keys = [k1, k2]

    # считаем 32 раундовые константы: C_i = L(Vec_128(i))
    constants = []
    for i in range(1, 33):
        c = [0] * 16
        c[15] = i
        constants.append(apply_L(c))

    # генерируем ключи K3...K10 по парам
    a, b = k1[:], k2[:]
    for i in range(4):
        for j in range(8):
            # ячейка Фейстеля: F(C, a, b) = (LSX(C, a) ^ b, a)
            temp = apply_X(constants[8 * i + j], a)
            temp = apply_S(temp)
            temp = apply_L(temp)
            a, b = apply_X(temp, b), a
        keys.append(a[:])
        keys.append(b[:])

    return keys


def encrypt_block(block, round_keys):
    """Зашифрование одного блока (128 бит)
    9 полных раундов (X -> S -> L) + наложение последнего ключа
    """
    state = list(block)
    for i in range(9):
        state = apply_X(round_keys[i], state)
        state = apply_S(state)
        state = apply_L(state)
    state = apply_X(round_keys[9], state)
    return state


def decrypt_block(block, round_keys):
    """Расшифрование одного блока в обратном порядке"""
    state = list(block)
    state = apply_X(round_keys[9], state)
    for i in range(8, -1, -1):
        state = apply_L_inv(state)
        state = apply_S_inv(state)
        state = apply_X(round_keys[i], state)
    return state


# Дополнение PKCS#7

def add_padding(data):
    """Добавляет дополнение до кратности 16"""
    n = 16 - (len(data) % 16)
    return data + bytes([n] * n)


def remove_padding(data):
    """Убирает дополнение PKCS#7"""
    n = data[-1]
    if n < 1 or n > 16:
        raise ValueError("Ошибка: неправильное дополнение")
    # проверяем что все байты дополнения одинаковые
    for i in range(n):
        if data[-(i + 1)] != n:
            raise ValueError("Ошибка: неправильное дополнение")
    return data[:-n]


# Режим ECB

def encrypt_ecb(plaintext, round_keys):
    data = add_padding(plaintext)
    result = bytearray()
    for i in range(0, len(data), 16):
        block = list(data[i:i + 16])
        enc = encrypt_block(block, round_keys)
        result.extend(enc)
    return bytes(result)


def decrypt_ecb(ciphertext, round_keys):
    if len(ciphertext) % 16 != 0:
        raise ValueError("Длина шифртекста не кратна 16")
    result = bytearray()
    for i in range(0, len(ciphertext), 16):
        block = list(ciphertext[i:i + 16])
        dec = decrypt_block(block, round_keys)
        result.extend(dec)
    return remove_padding(bytes(result))


# Режим CBC

def encrypt_cbc(plaintext, round_keys, iv):
    data = add_padding(plaintext)
    result = bytearray()
    prev = list(iv)
    for i in range(0, len(data), 16):
        block = list(data[i:i + 16])
        # XOR с предыдущим блоком шифртекста (или IV)
        xored = apply_X(prev, block)
        enc = encrypt_block(xored, round_keys)
        result.extend(enc)
        prev = enc
    return bytes(result)


def decrypt_cbc(ciphertext, round_keys, iv):
    if len(ciphertext) % 16 != 0:
        raise ValueError("Длина шифртекста не кратна 16")
    result = bytearray()
    prev = list(iv)
    for i in range(0, len(ciphertext), 16):
        block = list(ciphertext[i:i + 16])
        dec = decrypt_block(block, round_keys)
        plain = apply_X(prev, dec)
        result.extend(plain)
        prev = block
    return remove_padding(bytes(result))


# Режим CTR (гаммирование со счетчиком)

def encrypt_ctr(plaintext, round_keys, iv):
    result = bytearray()
    ctr = list(iv)
    for i in range(0, len(plaintext), 16):
        gamma = encrypt_block(ctr[:], round_keys)
        chunk_len = min(16, len(plaintext) - i)
        for j in range(chunk_len):
            result.append(plaintext[i + j] ^ gamma[j])
        # увеличиваем счетчик на 1
        for k in range(15, -1, -1):
            ctr[k] = (ctr[k] + 1) & 0xFF
            if ctr[k] != 0:
                break
    return bytes(result)


# расшифрование CTR = зашифрование CTR (симметричная операция)
decrypt_ctr = encrypt_ctr


# Режим OFB (гаммирование с обратной связью по выходу)

def encrypt_ofb(plaintext, round_keys, iv):
    result = bytearray()
    reg = list(iv)
    for i in range(0, len(plaintext), 16):
        reg = encrypt_block(reg, round_keys)
        chunk_len = min(16, len(plaintext) - i)
        for j in range(chunk_len):
            result.append(plaintext[i + j] ^ reg[j])
    return bytes(result)


# расшифрование OFB = зашифрование OFB (симметричная операция)
decrypt_ofb = encrypt_ofb


# Режим CFB (гаммирование с обратной связью по шифртексту)

def encrypt_cfb(plaintext, round_keys, iv):
    result = bytearray()
    prev = list(iv)
    for i in range(0, len(plaintext), 16):
        gamma = encrypt_block(prev, round_keys)
        chunk_len = min(16, len(plaintext) - i)
        ct_block = []
        for j in range(chunk_len):
            c = plaintext[i + j] ^ gamma[j]
            result.append(c)
            ct_block.append(c)
        # дополняем нулями если блок неполный
        ct_block += [0] * (16 - len(ct_block))
        prev = ct_block
    return bytes(result)


def decrypt_cfb(ciphertext, round_keys, iv):
    result = bytearray()
    prev = list(iv)
    for i in range(0, len(ciphertext), 16):
        gamma = encrypt_block(prev, round_keys)
        chunk_len = min(16, len(ciphertext) - i)
        ct_block = []
        for j in range(chunk_len):
            ct_block.append(ciphertext[i + j])
            result.append(ciphertext[i + j] ^ gamma[j])
        ct_block += [0] * (16 - len(ct_block))
        prev = ct_block
    return bytes(result)


# Тесты

def run_tests():
    """Проверка по тестовым векторам из ГОСТ Р 34.12-2015"""
    print("=" * 60)
    print("ТЕСТЫ: шифр Кузнечик (ГОСТ Р 34.12-2015)")
    print("=" * 60)

    # тестовый ключ и открытый текст из стандарта
    test_key = bytes([
        0x88, 0x99, 0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff,
        0x00, 0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77,
        0xfe, 0xdc, 0xba, 0x98, 0x76, 0x54, 0x32, 0x10,
        0x01, 0x23, 0x45, 0x67, 0x89, 0xab, 0xcd, 0xef,
    ])
    test_pt = bytes([
        0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x00,
        0xff, 0xee, 0xdd, 0xcc, 0xbb, 0xaa, 0x99, 0x88,
    ])
    expected_ct = bytes([
        0x7f, 0x67, 0x9d, 0x90, 0xbe, 0xbc, 0x24, 0x30,
        0x5a, 0x46, 0x8d, 0x42, 0xb9, 0xd4, 0xed, 0xcd,
    ])

    print(f"\nКлюч:      {test_key.hex()}")
    print(f"Открытый:  {test_pt.hex()}")
    print(f"Эталон:    {expected_ct.hex()}")

    rk = make_round_keys(test_key)

    # выводим раундовые ключи
    print("\nРаундовые ключи:")
    for i in range(10):
        print(f"  K{i+1:2d} = {bytes(rk[i]).hex()}")

    # зашифрование
    ct = encrypt_block(list(test_pt), rk)
    ct_bytes = bytes(ct)
    print(f"\nРезультат: {ct_bytes.hex()}")

    if ct_bytes == expected_ct:
        print("[OK] Зашифрование верно")
    else:
        print("[FAIL] Зашифрование ошибочно")
        return False

    # расшифрование
    pt = decrypt_block(ct, rk)
    pt_bytes = bytes(pt)
    print(f"Обратно:   {pt_bytes.hex()}")

    if pt_bytes == test_pt:
        print("[OK] Расшифрование верно")
    else:
        print("[FAIL] Расшифрование ошибочно")
        return False

    # тест на строке
    print("\n=========Тест режимов")
    test_str = "Привет, это тест Кузнечика!".encode('utf-8')
    ct_ecb = encrypt_ecb(test_str, rk)
    pt_ecb = decrypt_ecb(ct_ecb, rk)
    if pt_ecb == test_str:
        print("[OK] ECB")
    else:
        print("[FAIL] ECB")

    iv = os.urandom(16)
    ct_cbc = encrypt_cbc(test_str, rk, iv)
    pt_cbc = decrypt_cbc(ct_cbc, rk, iv)
    if pt_cbc == test_str:
        print("[OK] CBC")
    else:
        print("[FAIL] CBC")

    iv = os.urandom(16)
    ct_ctr = encrypt_ctr(test_str, rk, iv)
    pt_ctr = decrypt_ctr(ct_ctr, rk, iv)
    if pt_ctr == test_str:
        print("[OK] CTR")
    else:
        print("[FAIL] CTR")

    iv = os.urandom(16)
    ct_ofb = encrypt_ofb(test_str, rk, iv)
    pt_ofb = decrypt_ofb(ct_ofb, rk, iv)
    if pt_ofb == test_str:
        print("[OK] OFB")
    else:
        print("[FAIL] OFB")

    iv = os.urandom(16)
    ct_cfb = encrypt_cfb(test_str, rk, iv)
    pt_cfb = decrypt_cfb(ct_cfb, rk, iv)
    if pt_cfb == test_str:
        print("[OK] CFB")
    else:
        print("[FAIL] CFB")

    print("\nВсе тесты пройдены")
    return True


# Главная функция

def main():
    if len(sys.argv) < 2:
        print("Использование:")
        print("python kuznechik.py test")
        print("python kuznechik.py encrypt <вход> <выход> <ключ> [режим] [iv]")
        print("python kuznechik.py decrypt <вход> <выход> <ключ> [режим] [iv]")
        print()
        print("режим - ecb, cbc, ctr, ofb, cfb (по умолчанию ecb)")
        print("ключ  - 64 hex-символа (256 бит)")
        print("iv - 32 hex-символа (128 бит, нужен для всех режимов кроме ecb)")
        return

    cmd = sys.argv[1].lower()

    if cmd == "test":
        run_tests()
        return

    if cmd not in ("encrypt", "decrypt"):
        print(f"Неизвестная команда: {cmd}")
        return

    if len(sys.argv) < 5:
        print("Недостаточно аргументов. Нужны: вход, выход, ключ")
        return

    in_file = sys.argv[2]
    out_file = sys.argv[3]
    key_hex = sys.argv[4]

    mode = "ecb"
    if len(sys.argv) > 5:
        mode = sys.argv[5].lower()
    iv_hex = sys.argv[6] if len(sys.argv) > 6 else None

    # проверяем ключ
    if len(key_hex) != 64:
        print(f"Ключ должен быть 64 hex-символа, а не {len(key_hex)}")
        return
    try:
        key = bytes.fromhex(key_hex)
    except ValueError:
        print("Ключ содержит неправильные символы")
        return

    # IV для режимов с IV (все кроме ECB)
    iv = None
    if mode != "ecb":
        if mode not in ("cbc", "ctr", "ofb", "cfb"):
            print(f"Неизвестный режим: {mode}")
            return
        if iv_hex is None:
            if cmd == "encrypt":
                iv = os.urandom(16)
                print(f"IV (сохраните): {iv.hex()}")
            else:
                print(f"Для расшифрования в режиме {mode.upper()} нужен IV")
                return
        else:
            if len(iv_hex) != 32:
                print("IV должен быть 32 hex-символа")
                return
            iv = bytes.fromhex(iv_hex)

    # читаем файл
    if not os.path.exists(in_file):
        print(f"Файл не найден: {in_file}")
        return

    with open(in_file, 'rb') as f:
        data = f.read()
    print(f"Прочитано: {in_file} ({len(data)} б.)")

    # считаем раундовые ключи
    rk = make_round_keys(key)

    # таблица функций для каждого режима
    enc_funcs = {
        "ecb": lambda d: encrypt_ecb(d, rk),
        "cbc": lambda d: encrypt_cbc(d, rk, iv),
        "ctr": lambda d: encrypt_ctr(d, rk, iv),
        "ofb": lambda d: encrypt_ofb(d, rk, iv),
        "cfb": lambda d: encrypt_cfb(d, rk, iv),
    }
    dec_funcs = {
        "ecb": lambda d: decrypt_ecb(d, rk),
        "cbc": lambda d: decrypt_cbc(d, rk, iv),
        "ctr": lambda d: decrypt_ctr(d, rk, iv),
        "ofb": lambda d: decrypt_ofb(d, rk, iv),
        "cfb": lambda d: decrypt_cfb(d, rk, iv),
    }

    # зашифровываем/расшифровываем
    try:
        if cmd == "encrypt":
            result = enc_funcs[mode](data)
        else:
            result = dec_funcs[mode](data)
    except ValueError as e:
        print(f"Ошибка: {e}")
        return

    # записываем результат
    with open(out_file, 'wb') as f:
        f.write(result)
    print(f"Записано: {out_file} ({len(result)} б.)")


if __name__ == "__main__":
    main()
