# Try out storage locations

This folder only exists on the `demo/item-storage-location` branch of the fork. It is not part of
the pull request.

It starts a separate copy of Wardrowbe with its own database, a dev login, no AI and ten sample
items. It uses its own project name, volumes and port, so it can run next to a real instance
without touching it.

```bash
git clone -b demo/item-storage-location https://github.com/arnodeceuninck/wardrowbe.git wardrowbe-demo
cd wardrowbe-demo
docker compose -f demo/compose.yml up -d --build
```

Open http://localhost:3900 and log in with `demo@example.com` (any name). The sample items belong
to that address. The first build takes a few minutes and needs about 2 GB of free memory.

To open it from another device, such as a phone, use the machine's address instead:

```bash
DEMO_URL=http://192.168.1.20:3900 docker compose -f demo/compose.yml up -d --build
```

Remove everything again, data included:

```bash
docker compose -f demo/compose.yml down -v
```

## What to check

1. **See it:** items with a place show it on their card. Open one to see it in the details.
2. **Edit it:** open an item, press the pencil and change *Storage location*. Places already in use
   are suggested. Empty the field and save to remove the place.
3. **Filter:** open the filters and pick *Winter box*, then *No location*. Reload the page: the
   filter stays, because it is in the address.
4. **Search:** search for `box`.
5. **Move many at once:** filter on *No location*, press *Select all*, then the pin button in the
   bottom bar. Type a place and save.
6. **Add:** add an item with a photo and a storage location.
7. **Language:** switch the language in Settings and check the labels.
