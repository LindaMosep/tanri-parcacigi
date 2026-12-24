// "Kod yaz" parcasi: oyun.parcacik. Yeni hesap varsa 2 sn'de bir saklar.
import { havuz } from './atlama.js';

export default ({ oyun, adimda }) => {
  const h = havuz(oyun.parcacikDepo);
  let sure = 0, yeni = false;
  adimda((dt) => { if ((sure += dt) >= 2 && yeni) { sure = 0; yeni = false; h.sakla(); } });
  return { simule(f, d, n) { yeni = true; return h.simule(f, d, n); }, liste: h.liste };
};
