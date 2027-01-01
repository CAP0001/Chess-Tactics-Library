// «Доиграть с ботом». Нужны jQuery, chess.js 0.10.3 и chessboard.js 1.0.0.
// Вызов: PlayBot.open(['e4', 'c6', ...]) — список ходов в SAN.
const PlayBot = (() => {
    const ENGINE = 'https://cdnjs.cloudflare.com/ajax/libs/stockfish.js/10.0.2/stockfish.js';
    const PIECES = 'https://chessboardjs.com/img/chesspieces/wikipedia/{piece}.png';
    let game, board, engine, overlay, startMoves, userColor;
  
    function build() {
      overlay = document.createElement('div');
      overlay.style.cssText = 'position:fixed;inset:0;z-index:2000;background:rgba(0,0,0,.75);display:flex;align-items:center;justify-content:center';
      overlay.innerHTML = `
        <div role="dialog" aria-label="Игра с ботом" style="background:#2a2a30;color:#fff;padding:20px;border-radius:8px;width:min(520px,92vw,calc(100vh - 150px))">
          <div id="pb-status" aria-live="polite" style="margin-bottom:10px;font-weight:bold"></div>
          <div id="pb-board"></div>
          <div style="display:flex;gap:10px;margin-top:12px;flex-wrap:wrap">
            <select id="pb-level" aria-label="Сложность">
              <option value="1">Лёгкий</option>
              <option value="8" selected>Средний</option>
              <option value="20">Сильный</option>
            </select>
            <button id="pb-restart">Начать заново</button>
            <button id="pb-close">Закрыть</button>
          </div>
        </div>`;
      document.body.appendChild(overlay);
      overlay.querySelector('#pb-restart').onclick = reset;
      overlay.querySelector('#pb-close').onclick = close;
    }
  
    function startEngine() {
      // воркер с CDN напрямую запустить нельзя, поэтому через Blob
      const url = URL.createObjectURL(new Blob([`importScripts('${ENGINE}')`], { type: 'text/javascript' }));
      engine = new Worker(url);
      engine.onmessage = (e) => {
        const m = String(e.data).match(/^bestmove ([a-h][1-8])([a-h][1-8])([qrbn])?/);
        if (!m || game.turn() === userColor) return;
        game.move({ from: m[1], to: m[2], promotion: m[3] });
        update();
      };
      engine.postMessage('uci');
    }
  
    function askBot() {
      engine.postMessage('setoption name Skill Level value ' + overlay.querySelector('#pb-level').value);
      engine.postMessage('position fen ' + game.fen());
      engine.postMessage('go movetime 700');
    }
  
    function update() {
      board.position(game.fen());
      let text = game.turn() === userColor ? 'Ваш ход' : 'Бот думает…';
      if (game.in_checkmate()) text = game.turn() === userColor ? 'Мат. Бот победил' : 'Мат. Вы победили';
      else if (game.in_draw() || game.in_stalemate() || game.in_threefold_repetition()) text = 'Ничья';
      else if (game.in_check()) text += ' (шах)';
      overlay.querySelector('#pb-status').textContent = text;
    }
  
    function reset() {
      engine?.terminate();
      startEngine();
      game = new Chess();
      startMoves.forEach((san) => game.move(san));
      userColor = game.turn(); // вы играете за того, чей сейчас ход
      board.orientation(userColor === 'w' ? 'white' : 'black');
      update();
    }
  
    function open(moves) {
      if (overlay) close();
      startMoves = [...moves];
      build();
      board = Chessboard('pb-board', {
        draggable: true,
        pieceTheme: PIECES,
        onDragStart: (_, piece) => !game.game_over() && game.turn() === userColor && piece[0] === userColor,
        onDrop: (from, to) => {
          // пешка всегда превращается в ферзя
          if (!game.move({ from, to, promotion: 'q' })) return 'snapback';
          update();
          if (!game.game_over()) askBot();
        },
        onSnapEnd: () => board.position(game.fen()),
      });
      reset();
    }
  
    function close() {
      engine?.terminate();
      board?.destroy();
      overlay?.remove();
      overlay = null;
    }
  
    return { open, close };
  })();

(() => {
  const btn = document.getElementById('play-bot');
  const info = document.getElementById('step-info');
  const list = document.getElementById('moves-list-container');
  if (!btn || !info || !list) return;

  const SAN = /^(O-O(-O)?|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](=[QRBN])?)[+#]?[!?]*$/;

  function check() {
    const m = info.textContent.match(/(\d+)\s*из\s*(\d+)/);
    btn.hidden = !m || m[1] !== m[2];
  }

  btn.onclick = () => {
    // берём ходы прямо из списка «Ходы партии»
    const moves = [...list.querySelectorAll('*')]
      .filter((el) => !el.children.length)
      .map((el) => el.textContent.trim())
      .filter((text) => SAN.test(text))
      .map((text) => text.replace(/[!?]/g, ''));
    PlayBot.open(moves);
  };

  new MutationObserver(check).observe(info, { childList: true, characterData: true, subtree: true });
  check();
})();