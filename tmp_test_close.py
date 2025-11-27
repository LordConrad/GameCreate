import time
import LittleGameCreator as maker

print('Opening window for 1 second...')
maker.window(320, 240, 'close() test')
maker.refresh()
time.sleep(1.0)
maker.close()
print('Called maker.close()')
