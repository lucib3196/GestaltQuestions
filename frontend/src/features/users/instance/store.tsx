import { createStore } from "zustand";

import {
  createUserLookupSlice,
  type UserLookupState,
  type UserLookupStore,
} from "../store";

const initialState: UserLookupState = {
  selectedUsersById: {},
};

export type {
  SelectedUsersById,
  UserLookupState,
  UserLookupStore,
} from "../store";

export function createUserLookupStore(preloaded?: Partial<UserLookupState>) {
  return createStore<UserLookupStore>()((...args) => ({
    ...createUserLookupSlice<UserLookupStore>()(...args),
    ...initialState,
    ...preloaded,
  }));
}
