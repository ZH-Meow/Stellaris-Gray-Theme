const marker = '/*__SG_CHAT_WALLPAPER_ASSET__*/';

export function assertAscii(css) {
  if (/[^\x00-\x7f]/.test(css)) throw new Error('Overlay must be ASCII');
}

export function buildOverlay(raw, bytes) {
  assertAscii(raw);
  if (raw.split(marker).length !== 2) throw new Error('Expected exactly one wallpaper marker');
  if (bytes.toString('latin1', 0, 4) !== 'RIFF' || bytes.toString('latin1', 8, 12) !== 'WEBP') {
    throw new Error('Invalid chat-gray.webp');
  }
  const uri = 'data:image/webp;base64,' + bytes.toString('base64');
  return raw.replace(marker, `--sg-chat-wallpaper-url:url("${uri}");--sg-page-asset:1;`);
}
