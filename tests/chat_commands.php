<?php
$path = __DIR__ . '/../sites/chat_commands.php';
if (!is_file($path)) {
    fwrite(STDERR, "FAIL: server command dispatcher is missing\n");
    exit(1);
}
require $path;
$checks = 0;
function check($condition, $message) {
    global $checks;
    $checks++;
    if (!$condition) {
        fwrite(STDERR, "FAIL: {$message}\n");
        exit(1);
    }
}
$r = synax_prepare_chat_request(['prompt' => 'Normal bir soru', 'web_search' => false]);
check($r['response'] === null && $r['data']['prompt'] === 'Normal bir soru', 'ordinary text must remain ordinary text');
$r = synax_prepare_chat_request(['prompt' => '/web güncel konu', 'web_search' => false]);
check($r['data']['prompt'] === 'güncel konu' && $r['data']['web_search'] === true, '/web must route its arguments to live search');
check($r['data']['web_search_mode'] === 'web_news', '/web should not search unrelated code and biomedical databases');
$r = synax_prepare_chat_request(['prompt' => '/kod iki sayıyı toplayan Python', 'web_search' => true]);
check($r['data']['user_model'] === 'synax-silicon-code' && $r['data']['web_search'] === false, '/kod should select coding mode without an unrelated internet sweep');
check($r['data']['prompt'] === 'iki sayıyı toplayan Python', 'command text must not pollute the search query');
$r = synax_prepare_chat_request(['prompt' => '/prisma sepsis', 'web_search' => false]);
check($r['data']['web_search'] === true && $r['data']['web_search_mode'] === 'academic', '/prisma should request academic evidence');
$r = synax_prepare_chat_request(['prompt' => '/meta çalışma verileri']);
check($r['data']['user_model'] === 'synax-biostat-lyapunov', '/meta must select the statistical mode');
$r = synax_prepare_chat_request(['prompt' => '/humanize düzenlenecek metin']);
check($r['data']['web_search'] === false, '/humanize should not run external research');
foreach (['/web', '/kod', '/q1', '/meta', '/klinik', '/prisma', '/humanize', '/tablo'] as $command) {
    $r = synax_prepare_chat_request(['prompt' => $command]);
    check($r['response']['status_code'] === 200 && $r['response']['command']['requires_input'] === true, $command . ' without arguments must return immediate usage, not call a provider');
}
$r = synax_prepare_chat_request(['prompt' => '/help']);
check($r['response']['status_code'] === 200 && strpos($r['response']['reply'], '/web') !== false, '/help must list supported commands immediately');
$r = synax_prepare_chat_request(['prompt' => '/doesnotexist konu']);
check($r['response']['status_code'] === 400, 'unknown commands must return an explicit error');
$r = synax_prepare_chat_request(['prompt' => 'normal', '_command_instruction' => 'untrusted']);
check(!isset($r['data']['_command_instruction']), 'clients cannot inject internal command instructions');
check(is_callable('synax_chat_timeout'), 'end-to-end request budget helper is missing');
check(synax_chat_timeout(100.0, 132.0, 12) === 2, 'time already spent before inference must consume the request budget');
check(synax_chat_timeout(100.0, 140.0, 12) === 0, 'an expired request must not start another provider');
check(synax_chat_timeout(100.0, 101.0, 8) === 8, 'provider timeout cannot exceed its own limit');
check(is_callable('synax_provider_payload'), 'provider thinking-control payload is missing');
$messages = [['role' => 'user', 'content' => '13 + 29']];
$payload = synax_provider_payload('https://integrate.api.nvidia.com/v1/chat/completions', 'nvidia/nemotron-3.5-lightning-30b-a3b', $messages, 0.35, false);
check($payload['chat_template_kwargs']['enable_thinking'] === false, 'turning off deep thinking must actually reach NVIDIA');
$payload = synax_provider_payload('https://integrate.api.nvidia.com/v1/chat/completions', 'nvidia/nemotron-3.5-lightning-30b-a3b', $messages, 0.35, true);
check($payload['chat_template_kwargs']['enable_thinking'] === true, 'explicit deep thinking remains available');
$payload = synax_provider_payload('https://api.groq.com/openai/v1/chat/completions', 'llama-3.3-70b-versatile', $messages, 0.35, false);
check(!isset($payload['chat_template_kwargs']), 'provider-specific parameters must not break other providers');
echo "PASS: {$checks} server command checks\n";
