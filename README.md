# Шифр "Кузнечик" (ГОСТ Р 34.12-2015)

Практическая работа 1 по дисциплине "Криптографические методы защиты информации"

## Что в папке

- `kuznechik.html` - веб-интерфейс (открывается в браузере)
- `kuznechik.py` - консольная версия (Python 3)

## Как запустить GUI

Открыть файл `kuznechik.html` двойным кликом
Ничего устанавливать не нужно

## Как запустить консольную версию

Нужен Python 3.6 или новее. Внешние библиотеки не нужны

### Тесты

```
python kuznechik.py test
```

### Общий формат

```
python kuznechik.py encrypt <вход> <выход> <ключ> [режим] [iv]
python kuznechik.py decrypt <вход> <выход> <ключ> [режим] [iv]
```

### Параметры

- ключ - 64 hex-символа (256 бит)
- режим - ecb (по умолчанию), cbc, ctr, ofb, cfb
- iv - 32 hex-символа (128 бит), нужен для всех режимов кроме ecb

### Поддерживаемые режимы (ГОСТ Р 34.13-2015)

- ECB - простая замена (блоки шифруются независимо)
- CBC - простая замена с зацеплением
- CTR - гаммирование со счетчиком
- OFB - гаммирование с обратной связью по выходу
- CFB - гаммирование с обратной связью по шифртексту

### Примеры

Для краткости ключ обозначен как KEY:

```
KEY=8899aabbccddeeff0011223344556677fedcba98765432100123456789abcdef
```

IV для примеров:

```
IV=00112233445566778899aabbccddeeff
```

**ECB (по умолчанию, IV не нужен):**

```
python kuznechik.py encrypt input.txt encrypted.bin $KEY
python kuznechik.py decrypt encrypted.bin decrypted.txt $KEY
```

**CBC:**

```
python kuznechik.py encrypt input.txt encrypted.bin $KEY cbc $IV
python kuznechik.py decrypt encrypted.bin decrypted.txt $KEY cbc $IV
```

**CTR:**

```
python kuznechik.py encrypt input.txt encrypted.bin $KEY ctr $IV
python kuznechik.py decrypt encrypted.bin decrypted.txt $KEY ctr $IV
```

**OFB:**

```
python kuznechik.py encrypt input.txt encrypted.bin $KEY ofb $IV
python kuznechik.py decrypt encrypted.bin decrypted.txt $KEY ofb $IV
```

**CFB:**

```
python kuznechik.py encrypt input.txt encrypted.bin $KEY cfb $IV
python kuznechik.py decrypt encrypted.bin decrypted.txt $KEY cfb $IV
```

Если при шифровании в режимах CBC/CTR/OFB/CFB не указать IV, он будет сгенерирован автоматически и выведен в консоль. Сохраните его для расшифрования
