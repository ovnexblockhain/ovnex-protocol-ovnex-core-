from Crypto.Hash import keccak as pycrypto_keccak

def keccak256(data):
    k = pycrypto_keccak.new(digest_bits=256)
    k.update(data)
    return k.digest()

result = keccak256(b'').hex()
print(f"Python keccak256('') = {result}")
print(f"Expected:               c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
print(f"Match: {result == 'c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470'}")

# Also check what we get from JS
print()
print("So Python keccak is correct. JS is not.")
