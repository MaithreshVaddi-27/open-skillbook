import time

def notify(queue, msg):
    while True:
        try:
            queue.publish(msg)
            return
        except Exception:
            time.sleep(2)

def worker(queue):
    while True:
        msg = queue.consume()
        process(msg)
