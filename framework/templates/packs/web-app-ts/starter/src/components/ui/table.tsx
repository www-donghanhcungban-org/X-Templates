import type { ReactNode } from "react";

export interface Column {
  key: string;
  label: string;
  /** Số căn phải để so hàng dễ. */
  numeric?: boolean;
  /** Chữ dài: được ngắt giữa chữ để đường dẫn không đẩy bảng ra ngoài khung. Cột ngắn thì không, kẻo số tiền bị bẻ đôi. */
  long?: boolean;
}
export interface TableRow {
  id: string;
  cells: Record<string, ReactNode>;
  actions?: ReactNode;
}

/** Bảng dữ liệu; ở màn hẹp mỗi hàng thành một khối có nhãn, không phải kéo ngang. */
export function DataTable({ caption, columns, rows }: { caption: string; columns: Column[]; rows: TableRow[] }) {
  const hasActions = rows.some((row) => row.actions);
  return (
    <table className="block w-full sm:table">
      <caption className="sr-only">{caption}</caption>
      <thead className="sr-only sm:not-sr-only sm:table-header-group">
        <tr className="border-b border-line text-sm text-muted">
          {columns.map((column) => (
            <th key={column.key} scope="col" className={`px-4 py-3 font-medium ${column.numeric ? "text-right" : "text-left"}`}>
              {column.label}
            </th>
          ))}
          {hasActions ? (
            <th scope="col" className="px-4 py-3">
              <span className="sr-only">Thao tác</span>
            </th>
          ) : null}
        </tr>
      </thead>
      <tbody className="block divide-y divide-line sm:table-row-group">
        {rows.map((row) => (
          <tr key={row.id} className="block px-4 py-3 sm:table-row sm:p-0">
            {columns.map((column, index) => (
              <td
                key={column.key}
                className={`flex justify-between gap-6 py-1 sm:table-cell sm:px-4 sm:py-3 ${column.numeric ? "sm:text-right tabular-nums" : ""} ${index === 0 ? "text-base font-semibold sm:text-[length:inherit] sm:font-medium" : ""}`}
              >
                {index > 0 ? (
                  <span className="text-muted sm:hidden" aria-hidden>
                    {column.label}
                  </span>
                ) : null}
                <span
                  className={`min-w-0 ${column.long ? "wrap-anywhere" : "break-words"} ${index > 0 ? "text-right sm:text-inherit" : ""}`}
                >
                  {row.cells[column.key]}
                </span>
              </td>
            ))}
            {hasActions ? (
              <td className="flex justify-end pt-1 max-sm:-mr-4 sm:table-cell sm:py-1.5 sm:pr-2 sm:pl-4 sm:text-right">
                {row.actions}
              </td>
            ) : null}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
