export interface PrototypeStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

export interface PrototypeNote {
  id: string;
  body: string;
  created_at: string;
}

export interface PrototypeApi {
  request(path: "/v1/login", body: { email: string; password?: string }): Promise<{ token: string }>;
  request(path: "/v1/notes", body: null, token: string): Promise<{ notes: PrototypeNote[] }>;
  request(path: "/v1/notes", body: { body: string }, token: string): Promise<PrototypeNote>;
  reset(): void;
}

export declare const PROTOTYPE_TOKEN: string;
export declare function createPrototypeApi(storage: PrototypeStorage): PrototypeApi;
