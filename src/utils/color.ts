const HEX = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i;

/** Pick near-black or white for text sitting on a solid accent fill. */
export const readableTextColor = (color: string): '#05080F' | '#FFFFFF' => {
  const match = HEX.exec(color.trim());
  if (!match) return '#05080F';
  let hex = match[1];
  if (hex.length === 3) {
    hex = hex.split('').map((ch) => ch + ch).join('');
  }
  const value = Number.parseInt(hex, 16);
  const red = (value >> 16) & 0xff;
  const green = (value >> 8) & 0xff;
  const blue = value & 0xff;
  const luminance = (0.299 * red + 0.587 * green + 0.114 * blue) / 255;
  return luminance > 0.62 ? '#05080F' : '#FFFFFF';
};
