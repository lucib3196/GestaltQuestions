import api, { authHeaders } from "../../../shared/api/client";
import type { DeveloperLookupParams, UserDetailRead } from "./types";

/** Find accounts eligible for resource sharing. */
export default class UserLookupApi {
  private static readonly base = "/developer/user-lookup";

  /** Search eligible accounts, excluding existing recipient profiles. */
  static async lookupDevelopers(
    token: string,
    params: DeveloperLookupParams = {},
  ): Promise<UserDetailRead[]> {
    const response = await api.post<UserDetailRead[]>(
      `${this.base}/developers`,
      params,
      {
        headers: authHeaders(token),
      },
    );
    return response.data;
  }
}
