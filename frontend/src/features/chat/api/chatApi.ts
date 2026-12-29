import api, { authHeaders } from "../../../shared/api/client";
import type { ThreadRead } from "./types";

/** Create and list saved chat threads. */
export default class ChatApi {
  private static readonly base = "/threads";

  /** Save a chat thread for the current account. */
  static async createThreadId(
    token: string,
    threadId: string,
  ): Promise<ThreadRead> {
    try {
      const response = await api.post<ThreadRead>(
        `${this.base}/${threadId}/`,
        {},
        {
          headers: authHeaders(token),
        },
      );
      return response.data;
    } catch (error) {
      console.error("Failed to create thread id", error);
      throw error;
    }
  }

  /** List the current account’s saved threads. */
  static async getUserThreads(token: string): Promise<ThreadRead[]> {
    try {
      const response = await api.get<ThreadRead[]>(`${this.base}/`, {
        headers: authHeaders(token),
      });
      return response.data;
    } catch (error) {
      console.error("Failed to get user threads", error);
      throw error;
    }
  }
}
