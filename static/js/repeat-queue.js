// RepeatQueue — the "a missed item comes back at the end" queue,
// shared by the cases drill (drill.html) and the vocab player
// (vocab.html) so the repeat-at-the-end behavior is written once.
//
//   const q = new RepeatQueue(items);
//   q.current      // the item being asked now (null when done)
//   q.advance(ok)  // consume current; on a miss it is marked
//                  // attempted and pushed to the back
//   q.requeue(it)  // push an arbitrary item to the back (vocab
//                  // requeues a filtered repeat card)
//   q.take()       // consume current without requeueing
//   q.done / q.remaining / q.total
//
// Also normalizeAnswer(), the JS mirror of the server's normalize()
// (app.py): lowercase, strip, NFD, drop combining marks, ł -> l.
// Used for client-side repeat checks, where the answer is no longer
// secret because the server already revealed it on the first try.
class RepeatQueue {
  constructor(items) {
    this.items = items;
    this.total = items.length;
  }
  get current() { return this.items.length ? this.items[0] : null; }
  get remaining() { return this.items.length; }
  get done() { return this.items.length === 0; }
  take() { return this.items.shift(); }
  requeue(item) { this.items.push(item); }
  advance(ok) {
    const item = this.items.shift();
    if (!ok) {
      item.attempted = true;
      this.items.push(item);
    }
    return item;
  }
}

function normalizeAnswer(s) {
  return (s || "").trim().toLowerCase()
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/ł/g, "l")
    .normalize("NFC");
}
