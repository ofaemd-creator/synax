# Antigravity için devir notu (28 Aralık 2026)

Dal: `feat/sx-program-dili`, `feat/synax-lang-cli` üzerine kurulu. Ana çalışma klasöründeki kaydedilmemiş dosyalara dokunulmadı.

1. **SX programları:** `src/synax/program.py`, `src/synax/runtime/sx_runtime.h`. `run/check/build` program dosyalarını buraya yönlendirir; tek çekirdekli `.sx` davranışı aynıdır.
2. **SynaxMagicZIP:** `programs/smz.sx`.
3. **Hafıza çekirdeği:** `deploy/sovereign-llm/synaptic_memory.py`. Senin kaydedilmemiş dosyanla aynı ad ve arayüz; 4 testin değişmeden geçiyor. Birleştirirken bu sürümü al, çünkü eskisi:
   - "kasık" ile "kaşık"ı tek kayıt sayıp ikincisini atıyor (`fold_tr` üzerinden özet),
   - bozuk dosyada sessizce boşalıp ilk kayıtta eskisinin üzerine yazıyor (`_load` içindeki `except`),
   - her parçada bütün dosyayı yeniden yazıyor.
   Eski `synaptic_memory.json.gz` ilk açılışta `synaptic_memory.smz.db`'ye aktarılır, kendisi değişmez.
4. **`work_mode`:** `server.py` değişikliklerin henüz kayıtlı olmadığı için yama olarak duruyor: onları kaydettikten sonra `git apply deploy/sovereign-llm/server_work_mode.patch`. `api.php`'nin bu alanı sunucuya ilettiği doğrulanmadı.
5. **Yapılmadı:** canlı sunucuya kurulum, VS Code dil desteğinin program söz dizimine genişletilmesi.
