import urllib.request
import re

url = "https://raw.githubusercontent.com/monero-project/monero/master/src/mnemonics/english.h"
try:
    with urllib.request.urlopen(url, timeout=10) as r:
        content = r.read().decode('utf-8')
    # Extract words
    words_match = re.findall(r'"(\w+)"', content)
    # Filter to actual words (not C++ boilerplate)
    words = [w for w in words_match if len(w) >= 3 and w.isalpha() and w.islower()]
    print(f"Found {len(words)} words")
    if len(words) >= 1626:
        words = words[:1626]
        print(f"First 10: {words[:10]}")
        print(f"Last 5: {words[-5:]}")
        # Find our test words
        test_words = ["citadel", "cavernous", "sample", "gnaw", "morsel"]
        for w in test_words:
            if w in words:
                print(f"  '{w}' at index {words.index(w)}")
            else:
                print(f"  '{w}' NOT FOUND")
        # Save the wordlist
        with open("C:/Ovnex_Blockhain/ovnex-desktop-wallet/monero_wordlist.txt", 'w') as f:
            for word in words:
                f.write(word + '\n')
        print("Saved wordlist")
    else:
        print(f"WARNING: Only {len(words)} words found!")
        print("Content sample:", content[:500])
except Exception as e:
    print(f"Error fetching: {e}")
    # Try local approach - output a note
    print("Will need to include wordlist manually in the JS file")
