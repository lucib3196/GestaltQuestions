export type AccessLevel = "view" | "edit" | "full" | "owner";
export type ShareableAccessLevel = Exclude<AccessLevel, "owner">;

export type AccessRecipient = {
  user_id: string;
  email: string;
  first_name: string;
  last_name: string;
  username: string | null;
};

export type ResourceType = "question" | "collection";

export type CurrentAccessRead = {
  resource_id: string;
  resource_type: ResourceType;
  access_level: AccessLevel;
  source: "owner" | "direct" | "collection";
};

export type GrantRead = {
  id: string;
  resource_id: string;
  granted_by_id: string | null;
  granted_to_id: string;
  access_level: AccessLevel;
  created_at: string;
  updated_at: string;
};

export type ListedGrantRead = GrantRead & { resource_type: ResourceType };

export type GrantRecipientRead = GrantRead & AccessRecipient;

export type BatchShare = {
  resource_ids: string[];
  target_user_ids: string[];
  level: ShareableAccessLevel;
};
