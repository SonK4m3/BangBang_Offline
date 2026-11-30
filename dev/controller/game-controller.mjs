export async function click(client, selector, waitFor) {
  const query = `document.querySelector(${JSON.stringify(selector)})`;
  await waitFor(selector, () => client.evaluate(`!!${query} && !${query}.disabled`));
  await client.evaluate(`${query}.click()`);
}

export async function moveUntilObserved(a, observeRemote, initial, waitFor, trace) {
  await a.evaluate("document.querySelector('#battle-canvas').focus()");
  await a.call('Input.dispatchMouseEvent', {type: 'mousePressed', x: 640, y: 450, button: 'left', clickCount: 1});
  await a.call('Input.dispatchMouseEvent', {type: 'mouseReleased', x: 640, y: 450, button: 'left', clickCount: 1});

  for (const [key, code, windowsVirtualKeyCode] of [['d','KeyD',68], ['a','KeyA',65], ['s','KeyS',83], ['w','KeyW',87]]) {
    await a.call('Input.dispatchKeyEvent', {type:'keyDown', key, code, windowsVirtualKeyCode});
    trace?.input('client-1','keyDown',key);
    try {
      return await waitFor('remote movement', async () => {
        const actor = await observeRemote();
        return actor?.at && String(actor.at) !== String(initial) && actor;
      }, 2000);
    } catch (error) {
      if (error.message !== 'Timed out: remote movement') throw error;
    }
    finally { await a.call('Input.dispatchKeyEvent', {type:'keyUp', key, code, windowsVirtualKeyCode}); trace?.input('client-1','keyUp',key); }
  }
  throw new Error('Guest did not observe authoritative host movement');
}
