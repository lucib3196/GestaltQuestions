# Question and collection access

*Backend review · December 23, 2026*

**Every collection uses the same original question.** If *Statics* and *Mechanics Review* both include Maya’s beam problem, a correction appears in both courses. Removing the link from *Statics* affects only that course. Deleting the original affects both.

## 1. Who owns and shares a question?

Maya created the beam problem. She owns it and can share it directly with other developers. Each level includes the permissions above it.

```text
Maya’s beam problem
├── View   · Sam runs the problem, reads the code and downloads the files.
├── Edit   · Jo fixes the formula and can publish or archive the problem.
├── Full   · Alex can delete the original from every collection.
└── Owner  · Maya decides who gets direct access and can revoke it.
```

Only the owner of a question or collection can manage its direct shares. Even Full access doesn’t include that right.

## 2. What happens when someone adds a question to your collection?

You own *Statics*. You give Maya **Edit**, the lowest level that lets her add a question she can read. Anyone with Edit, Full or Owner access can also remove **any** question link. There’s no add-only option.

### Who added the question?

The system records the question owner’s ID on the collection link (`contributed_by_id`) only when the owner adds the question.

```text
Maya adds a question to Statics
├── She owns it      → The link records Maya as the contributor.
│                      Collaborators inherit access to the question.
└── John owns it     → The contributor field stays empty.
                       The link gives nobody new access.
```

### What access passes through the collection?

When Maya contributes her own problem, the following rules apply to current and future collaborators for as long as she owns it.

```text
Your Statics collection                       Maya’s beam problem
├── View   · Sam opens the collection.        → View, including downloads
├── Edit   · Jo adds or removes links.        → Edit, including publication
├── Full   · Pat can publish the collection.  → Edit
└── Owner  · You can share or delete it.      → Edit
```

Collection access alone never lets you delete the original question or manage its direct shares. **The strongest permission wins.** If Maya gives Jo direct View and you give Jo Edit on *Statics*, Jo can edit the problem.

## 3. What changes when you publish or remove something?

```text
Publish the collection  → Visitors see only its published questions.
Publish a question      → Anyone can find and run it, even in a private course.
Revoke a direct share   → Access through other shares or collections can remain.
Remove a contributor    → Their questions stay linked. They keep ownership.
Remove a question link  → Access through that link ends. The original survives.
Delete the collection   → Its questions survive.
Delete the question     → Every collection loses it.
```

The recorded contributor can withdraw their own question even after losing collection access, provided they still own it.

## 4. Edge cases and decisions

### A former contributor can still change the course

At the end of term, you revoke Maya’s Edit access to *Statics*. The team keeps the access it inherited through her contribution. Maya still owns the beam problem.

```text
Maya’s options after leaving
├── Edit or publish → The change applies everywhere the problem is used.
├── Withdraw        → Statics loses the link. Other courses keep it.
└── Delete          → Every course loses the question.
```

**Decision —** When a contributor leaves, should the course keep using the live question, remove it, or retain a separate copy the team controls?

### Your collection contains a question you can’t see

John shares a private question only with Maya. She can link it to *Statics* because she can read it and edit the collection.

```text
John’s private question in Statics
├── Maya can see it through John’s direct share.
├── You own Statics, but the question is hidden from your list.
└── If John revokes Maya’s only access, the link stays,
    but neither of you can see the question.
```

**Decision —** Should editors be able to add a question before the collection owner can see it?

