// Mã sản phẩm của chủ — framework không được chạm.
export function tongTien(giaTien: number[]): number {
  return giaTien.reduce((a, b) => a + b, 0);
}
