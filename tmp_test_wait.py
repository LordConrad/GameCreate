import LittleGameCreator as maker
import time

print('Opening window and waiting 1 second using maker.wait(1)')
maker.window(320, 240, 'wait() test')
maker.refresh()
maker.wait(1)
print('wait returned')
maker.close()
print('Closed')
