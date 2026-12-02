echo "=== Ovnex lib temizleniyor ==="
# Remove system libs that conflict (keep only app-specific ones)
cd ~/ovnex/lib
rm -f libc.so* libm.so* libpthread.so* libdl.so* librt.so* libgcc_s.so* libstdc++.so* \
      libz.so* libresolv* libnss* libutil* libcrypt* libgpg-error* libgcrypt* \
      liblzma* libsqlite3* libpcre* libexpat* libuuid* libreadline* libtinfo* \
      libncurses* libselinux* libpcap* 2>/dev/null || true
echo "Kalan lib sayisi: $(ls | wc -l)"
ls

echo "=== ovnexd test run ==="
~/ovnex/bin/ovnexd --version 2>&1 || echo "Still failing"