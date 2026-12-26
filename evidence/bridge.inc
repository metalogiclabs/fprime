    if (std::getenv("LIVE")) {
        const bool duplicate = std::getenv("DUP") != nullptr;
        const U8 chan = TEST_CHANNEL_ID_1;
        const char* srcName = "test/ut/output/bridge.bin";
        const char* destName = "bridge.bin";
        FwSizeType bytes;
        this->createAndVerifyTestFile(srcName, 4905, bytes);
        TransactionSetup setup;
        this->setupTxTransaction(srcName, destName, chan, TEST_GROUND_EID, Class::CLASS_2, TEST_PRIORITY,
                                 TxnState::TXN_STATE_S2, setup);
        ASSERT_EQ(expected,setup.expectedSeqNum);
        const U32 ticks = duplicate ? this->component.getInactivityTimerParam(chan) + 6 : 10;
        for (U32 tick=0; tick<ticks; ++tick) {
            this->invoke_to_run1Hz(0, 0);
            this->component.doDispatch();
            std::printf("@tick %u\n",tick);
            std::fflush(stdout);
            U32 count;
            ASSERT_EQ(1,std::scanf("%u",&count));
            for (U32 j=0;j<count;++j) {
                U32 n;
                ASSERT_EQ(1,std::scanf("%u",&n));
                ASSERT_LE(n+2,sizeof(m_internalDataBuffer));
                Fw::Buffer buf(m_internalDataBuffer, n+2);
                U8* b=buf.getData();
                const U16 desc=static_cast<U16>(Fw::ComPacketType::FW_PACKET_FILE);
                b[0]=static_cast<U8>(desc>>8);
                b[1]=static_cast<U8>(desc&255);
                for (U32 k=0;k<n;++k) {
                    unsigned int x;
                    ASSERT_EQ(1,std::scanf("%x",&x));
                    b[k+2]=static_cast<U8>(x);
                }
                this->invoke_to_dataIn(chan,buf);
                this->component.doDispatch();
            }
        }
        if (duplicate) {
            ASSERT_EVENTS_TxFileTransferCompleted_SIZE(0);
            ASSERT_EVENTS_TxFileTransferFailed_SIZE(1);
            ASSERT_EVENTS_TxInactivityTimeout_SIZE(1);
        } else {
            ASSERT_EVENTS_TxFileTransferCompleted_SIZE(1);
            ASSERT_EVENTS_TxFileTransferFailed_SIZE(0);
        }
        cleanupTestFile(srcName);
        return;
    }
