"use client";

import { createContext, type ReactNode, useContext } from "react";

/**
 * Mã của tổ chức có tên đang hiện trên màn hình. Chuyển trang trong ứng dụng chỉ dựng lại phần trang, không dựng lại layout,
 * nên form phải lấy mã từ đây: lấy từ trang thì màn hình còn ghi tổ chức cũ mà dữ liệu đã vào tổ chức mới.
 */
const ShownOrg = createContext("");

export const useShownOrg = (): string => useContext(ShownOrg);

export function ShownOrgProvider({ id, children }: { id: string; children: ReactNode }) {
  return <ShownOrg value={id}>{children}</ShownOrg>;
}
