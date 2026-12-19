from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Reminders(Case):
    def test_idle_scheduler(self):
        from threading import Event
        from modules.reminders import delivery

        class EndTest(Exception):
            pass

        waits = []
        def wait(delay):
            waits.append(delay)
            if len(waits)==2:
                raise EndTest
            delivery.wake(app)

        changed = Event()
        with patch.dict(app.extensions), patch.object(delivery,"Event",return_value=changed), \
             patch.object(changed,"wait",side_effect=wait), \
             patch.object(delivery,"Thread") as thread, \
             patch.object(delivery,"next_delay",side_effect=[None,3600]) as check, \
             patch.object(delivery,"poll") as poll:
            delivery.start(app)
            with self.assertRaises(EndTest):
                thread.call_args.kwargs["target"]()
            self.assertEqual(waits,[None,3600])
            self.assertEqual(check.call_count,2)
            poll.assert_not_called()

    def test_retry_identity(self):
        from modules.reminders import delivery
        from urllib.error import HTTPError
        from io import BytesIO
        import json
        row=dict(id=1,owner=10,revision=3,due=12345,name="Test",email="test@example.invalid")
        with app.app_context(),patch.object(delivery,"urlopen") as mail:
            mail.return_value.__enter__.return_value.status=201
            delivery.send(row)
            delivery.send(row)
            delivery.send(dict(row,revision=4))
            keys=[json.loads(call.args[0].data)["headers"]["idempotencyKey"] for call in mail.call_args_list]
            self.assertEqual(keys[0],keys[1])
            self.assertNotEqual(keys[0],keys[2])
            mail.side_effect=HTTPError("",400,"",{},BytesIO(b'{"code":"duplicate_parameter"}'))
            delivery.send(row)
            mail.side_effect=HTTPError("",400,"",{},BytesIO(b'{"code":"invalid_parameter"}'))
            with self.assertRaises(HTTPError):
                delivery.send(row)
