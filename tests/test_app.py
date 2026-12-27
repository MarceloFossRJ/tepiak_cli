import asyncio

from textual.widgets import Footer, Header

from tepiak_cli.app import TepiakCliApp


def test_app_starts_and_quits() -> None:
    async def run() -> TepiakCliApp:
        app = TepiakCliApp()
        async with app.run_test() as pilot:
            assert app.query_one(Header)
            assert app.query_one(Footer)
            await pilot.press("q")
        return app

    app = asyncio.run(run())
    assert app.return_code == 0
