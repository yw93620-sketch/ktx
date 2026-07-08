import subprocess, time, os, sys, threading, winsound

sys.path.insert(0, r'C:\Users\user\AppData\Local\Temp\ktx_extract\korail_KTX_macro_telegrambot-master\src')

BOT_TOKEN = os.environ.get('BOTTOKEN', '')
CHAT_ID = 5010101651

def curl_raw(args):
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    out, _ = proc.communicate(timeout=20)
    return out

def send_telegram(text):
    try:
        curl_raw(['curl', '-s', '-G',
            'https://api.telegram.org/bot' + BOT_TOKEN + '/sendMessage',
            '--data-urlencode', 'chat_id=' + str(CHAT_ID),
            '--data-urlencode', 'text=' + text])
    except:
        pass

def send_ntfy(text):
    for i in range(5):
        try:
            curl_raw(['curl', '-s', '-H', 'Title: KTX SEAT', '-H', 'Priority: max',
                      '-H', 'Tags: warning', '-d', text, 'ntfy.sh/ktx-alert'])
        except:
            pass
        time.sleep(3)

def play_alarm():
    for _ in range(15):
        winsound.Beep(1000, 500)
        winsound.Beep(1500, 500)
        winsound.Beep(2000, 500)

from korail2 import TrainType, ReserveOption, AdultPassenger, ToddlerPassenger
from services.korail_service import KorailService

korail = KorailService()
print('KTX login...', flush=True)
if not korail.login('010-4042-9717', 'skarnd1@'):
    print('Login failed!', flush=True)
    sys.exit(1)
print('KTX login OK - monitoring started (silent)', flush=True)

attempts = 0
while True:
    attempts += 1
    try:
        reservation = None
        trains = korail.search_trains(
            dep_date='20260711', src_locate='\uc11c\uc6b8', dst_locate='\ub3d9\ud574',
            dep_time='100000', max_dep_time='1130',
            train_type=TrainType.ALL, passenger_count=2, toddler_count=1, verbose=False)
        if trains:
            for t in trains:
                res = korail.reserve_train(t, option=ReserveOption.GENERAL_ONLY,
                    passenger_count=2, toddler_count=1)
                if res and res != 'DUPLICATE':
                    reservation = res
                    break

        if reservation:
            msg = 'KTX RESERVED! Seoul>Donghae - ' + str(reservation) + ' - PAY in 10min!'
            print('FOUND! ' + msg, flush=True)
            threading.Thread(target=play_alarm, daemon=True).start()
            threading.Thread(target=send_ntfy, args=(msg,), daemon=True).start()
            for i in range(10):
                send_telegram('[' + str(i+1) + '/10] ' + msg)
                time.sleep(5)
            # Wait 11 min for payment. If not paid, reservation auto-cancels -> retry
            print('Waiting 11min for payment... if not paid, will retry', flush=True)
            time.sleep(660)
            print('Resuming search (reservation likely expired)', flush=True)
    except Exception as e:
        ename = type(e).__name__
        if 'NeedToLogin' in ename:
            korail._relogin()
        elif 'DuplicateReservation' in ename:
            pass

    if attempts % 200 == 0:
        print('check #' + str(attempts), flush=True)

    time.sleep(5)
