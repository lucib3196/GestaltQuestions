import type { User } from "firebase/auth";
import { getIdToken } from "firebase/auth";

import api, { authHeaders } from "../../shared/api/client";
import type {
  UserCreate,
  UserRead,
  UserRole,
  ValidInstitutions,
} from "./types";

/** Register accounts and check workspace eligibility. */
export class UserAPI {
  private static readonly base = "/users";

  /** Authoring requires both the role and an existing developer profile. */
  static async canAuthor(user: User, account: UserRead): Promise<boolean> {
    if (!account.roles.includes("developer")) return false;
    const token = await getIdToken(user);
    const response = await api.get<{ id: string }>("/developer/profile/", {
      headers: authHeaders(token),
      validateStatus: (status) => [200, 403, 404].includes(status),
    });
    return response.status === 200 && Boolean(response.data.id);
  }

  /** Register a new account. */
  static async createUser(
    data: UserCreate,
    additionalData?: {
      role?: UserRole;
      institution?: ValidInstitutions | null;
    },
  ) {
    const payload = {
      user: data,
      role: additionalData?.role,
      institution: additionalData?.institution,
    };
    const response = await api.post<UserRead>(`${this.base}/`, payload);
    return response.data;
  }
  /** Fetch the signed-in account. */
  static async getUser(user: User): Promise<UserRead> {
    const token = await getIdToken(user);

    const response = await api.get<UserRead>(`${this.base}/`, {
      headers: authHeaders(token),
    });

    return response.data;
  }
}
