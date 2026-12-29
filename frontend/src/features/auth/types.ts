export type ValidInstitutions =
  | "University of California, Riverside"
  | "California State Polytechnic University, Pomona"
  | "Norco College";
export const AllowedInstitutions: ValidInstitutions[] = [
  "University of California, Riverside",
  "California State Polytechnic University, Pomona",
  "Norco College",
];
export type UserRole = "admin" | "developer" | "student" | "teacher";

export type UserBase = {
  first_name: string | null;
  last_name: string | null;
  username: string | null;
};

export type UserCreate = {
  first_name: string;
  last_name: string;
  password: string;
  username?: string;
  email: string;
};

export type UserRead = UserBase & {
  id: string | null;
  email: string | null;
  institution: ValidInstitutions | null;
  roles: UserRole[];
};
