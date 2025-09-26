// ページ読み込み完了後、30秒後に自動ログアウト
window.onload = () => {
    setTimeout(
        () => { document.getElementById('logout_link').click() },
        60 * 1000)
};