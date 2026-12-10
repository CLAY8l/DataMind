from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

import app.main as main
from app.api.dependencies.auth import get_current_user_id
from app.api.routes import conversations as conversations_route
from app.api.routes import datasets
from app.database import get_db
from app.models import Base, Dataset
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.message_repository import MessageRepository


OWNER_ID = "c9f49e26-8c31-4ca4-a4f6-f4ea2bb21916"
OTHER_OWNER_ID = "f1b833ae-918a-4a47-9c60-276e22cf7831"


@pytest.fixture
def dataset_api(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'dataset-api.sqlite'}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        users = Base.metadata.tables["users"]
        db.execute(users.insert(), [{"id": OWNER_ID}, {"id": OTHER_OWNER_ID}])
        db.commit()

    sessions = []
    current_owner = {"id": OWNER_ID}
    commit_state = {"count": 0, "fail_on": None}

    def override_current_user_id():
        return current_owner["id"]

    def override_get_db():
        with Session(engine) as db:
            sessions.append(db)
            original_commit = db.commit

            def commit():
                commit_state["count"] += 1
                if commit_state["count"] == commit_state["fail_on"]:
                    raise RuntimeError("simulated database commit failure")
                original_commit()

            db.commit = commit
            yield db

    previous_overrides = dict(main.app.dependency_overrides)
    main.app.dependency_overrides[get_current_user_id] = override_current_user_id
    main.app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(main.settings, "data_dir", str(tmp_path))

    try:
        yield {
            "client": TestClient(main.app),
            "engine": engine,
            "sessions": sessions,
            "current_owner": current_owner,
            "commit_state": commit_state,
        }
    finally:
        main.app.dependency_overrides.clear()
        main.app.dependency_overrides.update(previous_overrides)
        engine.dispose()


def install_successful_external_mocks(
    monkeypatch,
    dataset_api,
    *,
    publication_error: Exception | None = None,
):
    engine = dataset_api["engine"]
    sessions = dataset_api["sessions"]
    calls = {"storage": [], "events": []}
    prepared_path = Path("prepared_dataset.csv")

    def analyze_dataset(**kwargs):
        assert not sessions[-1].in_transaction()
        with Session(engine) as db:
            dataset = DatasetRepository(db).get_owned(
                kwargs["dataset_id"], OWNER_ID
            )
            assert dataset is not None
            assert dataset.upload_status == "pending"
            assert dataset.analysis_status == "processing"
        return {
            "dataset": [1, 2],
            "dataset_profile": {"rows": 2},
            "dataset_understanding": {"summary": "Sales data"},
            "selected_columns": [
                {"name": "revenue", "relevant": True},
                {"name": "unused", "relevant": False},
            ],
            "excluded_columns": [],
            "identified_kpis": [],
            "recommended_kpis": [],
            "kpi_results": [],
        }

    def export_selected_columns(**kwargs):
        return str(prepared_path)

    def upload_file(
        file_path: str,
        object_key: str,
        content_type: str = "text/csv",
    ):
        assert not sessions[-1].in_transaction()
        calls["storage"].append(
            {
                "file_path": file_path,
                "object_key": object_key,
                "content_type": content_type,
                "contents": (
                    Path(file_path).read_bytes()
                    if Path(file_path).is_file()
                    else None
                ),
            }
        )

    async def publish_dataset_prepared(event):
        assert not sessions[-1].in_transaction()
        calls["events"].append(event)
        if publication_error:
            raise publication_error

    monkeypatch.setattr(datasets.agent, "analyze_dataset", analyze_dataset)
    monkeypatch.setattr(
        datasets.exporter, "export_selected_columns", export_selected_columns
    )
    monkeypatch.setattr(datasets.storage_client, "upload_file", upload_file)
    monkeypatch.setattr(
        datasets.rabbitmq_publisher,
        "publish_dataset_prepared",
        publish_dataset_prepared,
    )
    return calls


def post_upload(client: TestClient):
    return client.post(
        "/api/v1/datasets/analyze",
        files={"file": ("orders.csv", b"revenue\n10\n20\n", "text/csv")},
        data={
            "dataset_description": "Orders",
            "user_message": "Analyze orders",
        },
    )


def test_authenticated_upload_persists_owner_and_both_objects(
    dataset_api, monkeypatch
):
    calls = install_successful_external_mocks(monkeypatch, dataset_api)

    response = post_upload(dataset_api["client"])

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "dataset_id",
        "dataset_profile",
        "dataset_understanding",
        "selected_columns",
        "excluded_columns",
        "identified_kpis",
        "recommended_kpis",
        "kpi_results",
        "prepared_dataset_rows",
        "prepared_dataset_columns",
        "storage",
        "event_id",
    }
    assert body["prepared_dataset_rows"] == 2
    assert body["prepared_dataset_columns"] == ["revenue"]
    assert body["storage"] == {
        "provider": "minio",
        "bucket": datasets.storage_client.bucket,
        "object_key": f"prepared/{body['dataset_id']}/prepared_dataset.csv",
    }

    assert [call["object_key"] for call in calls["storage"]] == [
        f"original/{body['dataset_id']}/original.csv",
        f"prepared/{body['dataset_id']}/prepared_dataset.csv",
    ]
    assert calls["storage"][0]["content_type"] == "text/csv"
    assert calls["storage"][1]["content_type"] == "text/csv"
    assert calls["storage"][0]["contents"] == b"revenue\n10\n20\n"
    assert list(Path(datasets.settings.data_dir).glob("datamind-upload-*")) == []

    event = calls["events"][0]
    assert event.data.dataset_id == body["dataset_id"]
    assert event.data.storage.object_key == body["storage"]["object_key"]
    assert event.data.rows == 2
    assert event.data.columns == 1

    with Session(dataset_api["engine"]) as db:
        record = DatasetRepository(db).get_owned(body["dataset_id"], OWNER_ID)
        assert record is not None
        assert record.user_id == OWNER_ID
        assert record.original_object_key == (
            f"original/{body['dataset_id']}/original.csv"
        )
        assert record.prepared_object_key == body["storage"]["object_key"]
        assert record.storage_provider == "minio"
        assert record.storage_bucket == datasets.storage_client.bucket
        assert record.file_size == len(b"revenue\n10\n20\n")
        assert record.row_count == 2
        assert record.column_count == 1
        assert record.upload_status == "completed"
        assert record.analysis_status == "completed"
        assert record.analysis_result["dataset_profile"] == {"rows": 2}


@pytest.mark.parametrize("failure", ["rabbitmq", "database"])
def test_upload_failure_records_failed_status(
    dataset_api, monkeypatch, failure
):
    publication_error = (
        RuntimeError("broker unavailable") if failure == "rabbitmq" else None
    )
    install_successful_external_mocks(
        monkeypatch, dataset_api, publication_error=publication_error
    )
    if failure == "database":
        dataset_api["commit_state"]["fail_on"] = 2

    response = post_upload(dataset_api["client"])

    assert response.status_code == 500
    assert response.json()["detail"] == "Dataset analysis failed."
    assert "broker unavailable" not in response.json()["detail"]
    assert "simulated database commit failure" not in response.json()["detail"]
    with Session(dataset_api["engine"]) as db:
        records = list(db.query(Dataset).all())
        assert len(records) == 1
        assert records[0].upload_status == "failed"
        assert records[0].analysis_status == "failed"


def test_dataset_conversation_chat_history_workflow(dataset_api, monkeypatch):
    calls = install_successful_external_mocks(monkeypatch, dataset_api)
    client = dataset_api["client"]

    upload_response = post_upload(client)

    assert upload_response.status_code == 200
    upload_body = upload_response.json()
    dataset_id = upload_body["dataset_id"]
    assert [call["object_key"] for call in calls["storage"]] == [
        f"original/{dataset_id}/original.csv",
        f"prepared/{dataset_id}/prepared_dataset.csv",
    ]
    assert len(calls["events"]) == 1
    event = calls["events"][0]
    assert event.event_type == "dataset.prepared"
    assert event.event_version == "1.0"
    assert event.data.dataset_id == dataset_id
    assert event.data.storage.object_key == upload_body["storage"]["object_key"]

    create_response = client.post(
        "/api/v1/conversations/",
        json={"dataset_id": dataset_id},
    )
    assert create_response.status_code == 200
    conversation_id = create_response.json()["conversation_id"]
    assert create_response.json() == {
        "conversation_id": conversation_id,
        "dataset_id": dataset_id,
    }

    with Session(dataset_api["engine"]) as db:
        MessageRepository(db).create(
            OWNER_ID,
            conversation_id,
            "user",
            "Completed earlier question",
        )
        MessageRepository(db).create(
            OWNER_ID,
            conversation_id,
            "user",
            "Pending earlier question",
            status="pending",
        )
        MessageRepository(db).create(
            OWNER_ID,
            conversation_id,
            "user",
            "Failed earlier question",
            status="failed",
        )
        db.commit()

    chat_calls = {}

    class FakeChatService:
        def chat(
            self,
            dataset_id,
            conversation_id,
            user_question,
            analysis_result,
            conversation_history,
        ):
            request_session = dataset_api["sessions"][-1]
            assert not request_session.in_transaction()
            with Session(dataset_api["engine"]) as db:
                messages = MessageRepository(db).list_for_conversation(
                    OWNER_ID,
                    conversation_id,
                )
            chat_calls["pending_committed"] = any(
                message.role == "user"
                and message.content == user_question
                and message.status == "pending"
                for message in messages
            )
            chat_calls["analysis_result"] = analysis_result
            chat_calls["history"] = conversation_history
            return {
                "dataset_id": dataset_id,
                "conversation_id": conversation_id,
                "answer": "There are two rows.",
                "tool_results": [{"tool": "count_rows", "result": 2}],
            }

    monkeypatch.setattr(
        conversations_route,
        "chat_service",
        FakeChatService(),
    )
    chat_response = client.post(
        f"/api/v1/conversations/{conversation_id}/chat",
        json={
            "dataset_id": dataset_id,
            "message": "How many rows?",
        },
    )
    assert chat_response.status_code == 200
    assert chat_response.json() == {
        "dataset_id": dataset_id,
        "conversation_id": conversation_id,
        "answer": "There are two rows.",
        "tool_results": [{"tool": "count_rows", "result": 2}],
    }
    assert chat_calls["pending_committed"] is True
    assert chat_calls["analysis_result"]["dataset_profile"] == {"rows": 2}
    assert chat_calls["history"] == [
        {"role": "user", "content": "Completed earlier question"}
    ]

    with Session(dataset_api["engine"]) as db:
        messages = MessageRepository(db).list_for_conversation(
            OWNER_ID,
            conversation_id,
        )
    assert next(
        message for message in messages if message.content == "How many rows?"
    ).status == "completed"
    assert next(
        message for message in messages if message.content == "There are two rows."
    ).role == "assistant"

    history_response = client.get(
        f"/api/v1/conversations/{conversation_id}"
    )
    assert history_response.status_code == 200
    history_body = history_response.json()
    assert history_body["conversation_id"] == conversation_id
    assert history_body["dataset_id"] == dataset_id
    saved_answer = next(
        message
        for message in history_body["messages"]
        if message["content"] == "There are two rows."
    )
    assert saved_answer["role"] == "assistant"
    assert saved_answer["status"] == "completed"
    assert saved_answer["message_id"]
    assert saved_answer["timestamp"]

    mismatch_dataset_id = create_completed_dataset(
        dataset_api["engine"],
        OWNER_ID,
    )
    mismatch_response = client.post(
        f"/api/v1/conversations/{conversation_id}/chat",
        json={"dataset_id": mismatch_dataset_id, "message": "Wrong dataset"},
    )
    assert mismatch_response.status_code == 404

    dataset_api["current_owner"]["id"] = OTHER_OWNER_ID
    assert client.get(f"/api/v1/datasets/{dataset_id}").status_code == 404
    assert client.get(
        f"/api/v1/conversations/{conversation_id}"
    ).status_code == 404


def create_completed_dataset(engine, owner_id: str) -> str:
    dataset_id = str(uuid4())
    with Session(engine) as db:
        DatasetRepository(db).create(
            owner_id,
            {
                "id": dataset_id,
                "name": "Orders",
                "original_filename": "orders.csv",
                "file_format": "csv",
                "file_size": 14,
                "description": "Order details",
                "storage_bucket": datasets.storage_client.bucket,
                "original_object_key": f"original/{dataset_id}/original.csv",
                "prepared_object_key": (
                    f"prepared/{dataset_id}/prepared_dataset.csv"
                ),
                "upload_status": "completed",
                "analysis_status": "completed",
                "analysis_result": {"dataset_profile": {"rows": 2}},
            },
        )
        db.commit()
    return dataset_id


def test_get_dataset_is_owner_scoped_and_hides_local_paths(dataset_api):
    dataset_id = create_completed_dataset(dataset_api["engine"], OWNER_ID)

    response = dataset_api["client"].get(f"/api/v1/datasets/{dataset_id}")

    assert response.status_code == 200
    assert response.json() == {
        "dataset_id": dataset_id,
        "dataset_description": "Order details",
        "analysis_result": {"dataset_profile": {"rows": 2}},
    }
    assert "file_path" not in response.json()

    dataset_api["current_owner"]["id"] = OTHER_OWNER_ID
    other_owner_response = dataset_api["client"].get(
        f"/api/v1/datasets/{dataset_id}"
    )
    assert other_owner_response.status_code == 404
    assert other_owner_response.json()["detail"] == "Dataset not found."


def test_dataset_access_check_is_owner_scoped(dataset_api):
    dataset_id = create_completed_dataset(dataset_api["engine"], OWNER_ID)

    owner_response = dataset_api["client"].get(
        f"/api/v1/datasets/{dataset_id}/access"
    )
    assert owner_response.status_code == 204
    assert owner_response.content == b""

    dataset_api["current_owner"]["id"] = OTHER_OWNER_ID
    other_owner_response = dataset_api["client"].get(
        f"/api/v1/datasets/{dataset_id}/access"
    )
    assert other_owner_response.status_code == 403
    assert other_owner_response.json()["detail"] == (
        "You do not have access to this dataset."
    )


def test_upload_rejects_oversized_stream_and_cleans_temporary_files(
    dataset_api, monkeypatch
):
    monkeypatch.setattr(datasets.settings, "max_upload_size_mb", 1)

    response = dataset_api["client"].post(
        "/api/v1/datasets/analyze",
        files={"file": ("large.csv", b"x" * (1024 * 1024 + 1), "text/csv")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "File exceeds the maximum upload size."
    assert list(Path(datasets.settings.data_dir).glob("datamind-upload-*")) == []
    with Session(dataset_api["engine"]) as db:
        assert db.query(Dataset).count() == 0


@pytest.mark.parametrize(
    ("filename", "content", "expected_status"),
    [
        ("unsupported.txt", b"data", 400),
        ("mismatch.xlsx", b"not an xlsx workbook", 400),
        ("empty.csv", b"", 400),
    ],
)
def test_upload_rejects_invalid_format_or_content(
    dataset_api, filename, content, expected_status
):
    response = dataset_api["client"].post(
        "/api/v1/datasets/analyze",
        files={"file": (filename, content, "application/octet-stream")},
    )

    assert response.status_code == expected_status
    with Session(dataset_api["engine"]) as db:
        assert db.query(Dataset).count() == 0


def test_storage_failure_cleans_only_confirmed_uploaded_object(
    dataset_api, monkeypatch
):
    install_successful_external_mocks(monkeypatch, dataset_api)
    upload_calls = []
    deleted_objects = []

    def upload_file(*, file_path, object_key, content_type="text/csv"):
        upload_calls.append(object_key)
        if len(upload_calls) == 2:
            raise RuntimeError("storage unavailable")

    monkeypatch.setattr(datasets.storage_client, "upload_file", upload_file)
    monkeypatch.setattr(
        datasets.storage_client,
        "delete_object",
        deleted_objects.append,
    )

    response = post_upload(dataset_api["client"])

    assert response.status_code == 500
    assert len(upload_calls) == 2
    assert deleted_objects == list(reversed(upload_calls))
    with Session(dataset_api["engine"]) as db:
        record = db.query(Dataset).one()
        assert record.upload_status == "failed"
        assert record.analysis_status == "failed"


def test_publish_failure_retains_objects_for_uncertain_broker_acceptance(
    dataset_api, monkeypatch
):
    install_successful_external_mocks(
        monkeypatch,
        dataset_api,
        publication_error=RuntimeError("broker unavailable"),
    )
    deleted_objects = []
    monkeypatch.setattr(
        datasets.storage_client,
        "delete_object",
        deleted_objects.append,
    )

    response = post_upload(dataset_api["client"])

    assert response.status_code == 500
    assert deleted_objects == []


def test_cleanup_never_deletes_an_object_outside_the_dataset_namespace(
    monkeypatch,
):
    deleted_objects = []
    monkeypatch.setattr(
        datasets.storage_client,
        "delete_object",
        deleted_objects.append,
    )

    datasets._cleanup_uploaded_objects(
        "dataset-1",
        ["prepared/dataset-2/prepared_dataset.csv"],
    )

    assert deleted_objects == []


def test_dataset_endpoints_reject_missing_and_invalid_authentication(
    dataset_api, monkeypatch
):
    dataset_api["client"].app.dependency_overrides.pop(get_current_user_id)
    monkeypatch.setattr(
        main,
        "create_auth_service_client",
        lambda: httpx.AsyncClient(
            base_url="http://auth-service.test",
            transport=httpx.MockTransport(
                lambda _request: httpx.Response(401, json={"detail": "invalid"})
            ),
        ),
    )

    with TestClient(main.app) as client:
        missing = client.get("/api/v1/datasets/any-id")
        missing_access = client.get("/api/v1/datasets/any-id/access")
        missing_upload = client.post(
            "/api/v1/datasets/analyze",
            files={"file": ("orders.csv", b"revenue\n10\n", "text/csv")},
        )
        invalid = client.get(
            "/api/v1/datasets/any-id",
            headers={"Authorization": "Bearer invalid-token"},
        )
        invalid_access = client.get(
            "/api/v1/datasets/any-id/access",
            headers={"Authorization": "Bearer invalid-token"},
        )
        invalid_upload = client.post(
            "/api/v1/datasets/analyze",
            files={"file": ("orders.csv", b"revenue\n10\n", "text/csv")},
            headers={"Authorization": "Bearer invalid-token"},
        )

    assert missing.status_code == 401
    assert missing_access.status_code == 401
    assert missing_upload.status_code == 401
    assert invalid.status_code == 401
    assert invalid_access.status_code == 401
    assert invalid_upload.status_code == 401
