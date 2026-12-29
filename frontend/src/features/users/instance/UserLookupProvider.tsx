import { type PropsWithChildren, useState } from "react";

import { UserLookupStoreContext } from "./context";
import { createUserLookupStore } from "./store";

export function UserLookupProvider({ children }: PropsWithChildren) {
  const [store] = useState(() => createUserLookupStore());
  return (
    <UserLookupStoreContext.Provider value={store}>
      {children}
    </UserLookupStoreContext.Provider>
  );
}
