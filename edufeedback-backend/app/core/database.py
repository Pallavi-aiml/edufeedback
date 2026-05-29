from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.core.config import settings
import logging
import certifi

logger = logging.getLogger(__name__)

# Global client reference
_client: AsyncIOMotorClient = None


async def connect_db():
    """Initialize MongoDB connection and Beanie ODM."""
    global _client

    # Import models here to avoid circular imports
    from app.models.user import User
    from app.models.course import Course
    from app.models.feedback import Feedback

    logger.info("Connecting to MongoDB Atlas...")
    _client = AsyncIOMotorClient(settings.MONGODB_URL, tlsCAFile=certifi.where())

    await init_beanie(
        database=_client[settings.DATABASE_NAME],
        document_models=[User, Course, Feedback],
    )
    logger.info(f"Connected to database: {settings.DATABASE_NAME}")

    # Seed admin account on first startup
    await seed_admin()


async def disconnect_db():
    """Close MongoDB connection."""
    global _client
    if _client:
        _client.close()
        logger.info("Disconnected from MongoDB")


async def seed_admin():
    """Create default admin account if it doesn't exist."""
    from app.models.user import User
    from app.core.security import hash_password

    existing = await User.find_one(User.email == settings.SEED_ADMIN_EMAIL)
    if not existing:
        admin = User(
            name=settings.SEED_ADMIN_NAME,
            email=settings.SEED_ADMIN_EMAIL,
            hashed_password=hash_password(settings.SEED_ADMIN_PASSWORD),
            role="admin",
        )
        await admin.insert()
        logger.info(f"Seeded admin account: {settings.SEED_ADMIN_EMAIL}")

        # Seed sample courses
        await seed_sample_courses(str(admin.id))


async def seed_sample_courses(admin_id: str):
    """Add sample courses for demo purposes."""
    from app.models.course import Course

    sample_courses = [
        Course(
            title="Introduction to Machine Learning",
            code="CS401",
            instructor="Dr. Priya Sharma",
            description="Fundamentals of ML algorithms, supervised and unsupervised learning, neural networks basics.",
            category="Computer Science",
            credits=4,
            admin_id=admin_id,
            active=True,
        ),
        Course(
            title="Advanced Data Structures",
            code="CS302",
            instructor="Prof. Rahul Verma",
            description="Trees, graphs, hash tables, dynamic programming and algorithm complexity analysis.",
            category="Computer Science",
            credits=3,
            admin_id=admin_id,
            active=True,
        ),
        Course(
            title="Business Communication",
            code="BUS201",
            instructor="Ms. Anita Patel",
            description="Professional communication, presentation skills, technical writing and workplace communication.",
            category="Business",
            credits=2,
            admin_id=admin_id,
            active=True,
        ),
    ]
    for course in sample_courses:
        await course.insert()
    logger.info(f"Seeded {len(sample_courses)} sample courses")
