import controller
import logging

logging.basicConfig(
    filename='Logs.log',
    level=logging.DEBUG,
    format='%(asctime)s %(message)s'
)
if __name__ == '__main__':
    controller.startController()