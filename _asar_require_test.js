try {
  const c = require('C:\\\\Ovnex_Blockhain\\\\_asar_test\\\\ovnex_crypto');
  console.log('WORKS:', c.generateWallet().address.substring(0,15));
} catch(e) {
  console.log('REAL ERROR:', e.message.substring(0,300));
}
