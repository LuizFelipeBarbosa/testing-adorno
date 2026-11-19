# Coding guide: thread census

Version: frozen with tag `concepts-v1`.

This guide covers two coding tasks on YouTube comment threads under official music videos. Both use the definitions in `docs/codebook.md`; read that guide first. Only the codes listed here are recorded.

## Task P: top-level comments

Each item is a top-level comment (`is_reply` is false). Record only OBJECT, STANCE and FORM, exactly as defined in `docs/codebook.md` (sections A and D, including the general rules and the stance rules).

Output, one JSON object per line, in the order given:

```json
{"item_id": "C00001", "unsure": false, "object": "M", "stance": "NEG", "form": "BARE"}
```

`form` is null unless `stance` is NEG or MIXED.

## Task R: replies in threads

Each item is a reply. Items come grouped by thread: consecutive items with the same `thread_id` are replies under the same top-level comment (`parent_text`), in the order they are stored. Read a thread's earlier replies as context for the later ones: a reply often answers another reply, not the top-level comment.

Record, as defined in `docs/codebook.md`: STANCE, FORM, `attacks_person`, `parent_stance` and `relation` (sections D and E). `relation` is always relative to the top-level comment, even when the reply addresses someone else in the thread; use OTHER when the reply takes no position on what the top-level comment says.

Record two further codes.

**`addressee`**: whom the reply is speaking to.

| Code | Meaning |
|---|---|
| PARENT | The author of the top-level comment |
| REPLIER | Another person replying in the thread (named, tagged, or clear from the thread) |
| ARTIST | The artist |
| NOBODY | No one in particular, or cannot be told |

**`side`**: where the reply stands on the song or artist in this exchange.

| Code | Meaning |
|---|---|
| DEFENDS | Takes the song's or artist's side: praises it, rejects criticism of it, or goes after its critics |
| CRITICIZES | Takes a critical side: criticizes the song or artist, agrees with criticism of it, or goes after its fans |
| NEITHER | Does neither, or cannot be told |

`side` is about which side the reply is on, whatever its manner. A reply that insults a critic is DEFENDS with `attacks_person` true. A reply that calmly explains why the criticism is wrong is DEFENDS with `attacks_person` false.

Output, one JSON object per line, in the order given:

```json
{"item_id": "T00001", "unsure": false, "stance": "POS", "form": null, "attacks_person": true, "parent_stance": "NEG", "relation": "DISMISS", "addressee": "PARENT", "side": "DEFENDS"}
```
