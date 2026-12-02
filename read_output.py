with open("/tmp/fresh_restore_out.txt", "r") as f:
    content = f.read()
print(content[-5000:])