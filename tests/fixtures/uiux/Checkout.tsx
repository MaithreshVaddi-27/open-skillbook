export function Checkout() {
  return (
    <div>
      <button onClick={save}>Save changes</button>
      <button onClick={deleteWorkspace}>Delete Workspace</button>
      <input placeholder="Card number" />
      <input placeholder="Email" />
      <select><option>Country</option><option>US</option></select>
      <button onClick={pay}>Pay</button>
    </div>
  );
}
