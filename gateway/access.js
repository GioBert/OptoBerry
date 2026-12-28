(() => {
  const mode = document.body.dataset.mode;
  const en = localStorage.lang === 'en';
  const t = (it, english) => en ? english : it;
  const get = id => document.getElementById(id);
  if (mode) {
    document.documentElement.lang = t('it','en');
    const reset = mode === 'reset';
    const form = document.forms[0];
    document.querySelectorAll(reset ? '.login' : '.reset').forEach(el => el.remove());
    if (en) document.querySelectorAll('[data-en]').forEach(el => el.textContent = el.dataset.en);
    get('language').textContent = t('EN','IT');
    get('language').onclick = () => {
      localStorage.lang = t('en','it');
      location.replace(location.href);
    };
    document.querySelector('h1').textContent = reset ? t('Nuova password','Reset password') : t('Accedi al pannello','Sign in to the panel');
    get('guide').textContent = reset ? t('Chiedi il codice all’amministratore del Raspberry. Vale 10 minuti. La nuova password sarà per tutti e disconnetterà ogni dispositivo.', 'Ask the Raspberry administrator for a code. It expires in 10 minutes. Changing the shared password signs everyone out.') : '';
    get('passwordLabel').textContent = reset ? t('Nuova password · almeno 15 caratteri','New password · 15 characters minimum') : 'Password';
    if (reset) {
      form.elements.password.autocomplete = 'new-password';
      form.elements.password.minLength = 15;
    }
    form.querySelector('button').textContent = reset ? t('Salva password','Save password') : t('Accedi','Sign in');
    const message = get('feedback');
    message.textContent = ({
      wait:t('Troppi tentativi. Riprova tra un minuto.','Too many attempts. Try again in a minute.'),
      invalid:t('Controlla le credenziali.','Check your credentials.'),
      match:t('Usa almeno 15 caratteri e ripeti la stessa password.','Use at least 15 characters and enter the same password twice.'),
      expired:t('Codice scaduto o non valido.','Expired or invalid code.')
    })[message.dataset.error] || (location.search === '?changed=1' ? t('Password aggiornata. Accedi con quella nuova.','Password updated. Sign in again.') : '');
    addEventListener('pagehide', () => form.reset());
    return;
  }
  const button = document.createElement('button');
  const label = () => button.textContent = document.documentElement.lang === 'en' ? 'Sign out' : 'Esci';
  label();
  new MutationObserver(label).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  get('lang').after(button);
  const leave = () => {
    document.body.hidden = true;
    location.replace('/auth/login');
  };
  button.onclick = async () => {
    button.disabled = true;
    try {
      const result = await fetch('/auth/logout',{method:'POST',body:new URLSearchParams()});
      if (result.status !== 204) throw Error();
      localStorage.setItem('optoberry.logout', String(Date.now()));
      leave();
    } catch {
      button.disabled = false;
      alert(t('Uscita non riuscita. Riprova.','Could not sign out. Try again.'));
    }
  };
  async function check() {
    try {
      if ((await fetch('/auth/status')).status === 401) leave();
    } catch {}
  }
  addEventListener('storage', e => { if (e.key === 'optoberry.logout') leave(); });
  addEventListener('pagehide', () => { document.body.hidden = true; });
  addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) check(); });
  setInterval(check, 15000);
})();
